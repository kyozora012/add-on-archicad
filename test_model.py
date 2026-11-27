"""Uji A1: model mesin dan pembaca Analytical Model.

- Fixture sintetis (tests/data/portal_sintetis_raw.json) selalu diuji, tanpa ArchiCAD.
  Hitungan tangan untuk nilai yang diharapkan ada di komentar.
- tests/data/portal_raw.json (ekspor ArchiCAD nyata) diuji bila ada; jika belum ada di-skip.
"""
import copy
import json
import math
from pathlib import Path

import pytest

from bridge.analytical import RawFormatError, main, raw_to_model
from bridge.units import SourceUnits, UnitsError, UnitsNotVerified
from engine.core.model import (
    Load, LoadCase, Member, MemberKind, ModelError, Node, Restraint, Section, StructuralModel,
)

DATA = Path(__file__).parent / "data"
SINTETIS = DATA / "portal_sintetis_raw.json"
NYATA = DATA / "portal_raw.json"

# Satuan fixture sintetis (ditetapkan saat fixture dibuat, bukan asumsi tentang ArchiCAD).
U_SINTETIS = SourceUnits(length="m", force="N", angle="rad", verified=True)


@pytest.fixture
def raw():
    return json.loads(SINTETIS.read_text(encoding="utf-8"))


@pytest.fixture
def model(raw):
    return raw_to_model(raw, U_SINTETIS)


# ------------------------------------------------------------------ jumlah dan geometri
def test_jumlah(model):
    assert len(model.nodes) == 4
    assert len(model.members) == 3
    assert len(model.members_of_kind(MemberKind.COLUMN)) == 2
    assert len(model.members_of_kind(MemberKind.BEAM)) == 1
    assert len(model.supports) == 2
    assert len(model.load_cases) == 2
    assert len(model.combinations) == 1


def test_satuan_mm(model):
    assert model.units["length"] == "mm" and model.units["force"] == "N"
    # node 2 di (0, 0, 3.5 m) -> (0, 0, 3500 mm)
    n2 = model.nodes["n2"]
    assert (n2.x_mm, n2.y_mm, n2.z_mm) == (0.0, 0.0, 3500.0)


def test_panjang(model):
    # kolom 3.5 m = 3500 mm; balok dari x=0 ke x=6 m = 6000 mm
    L = {m.kind.value + str(i): model.member_length_mm(mid) for i, (mid, m) in enumerate(model.members.items())}
    assert sorted(L.values()) == [3500.0, 3500.0, 6000.0]


def test_penampang(model):
    secs = {s.name: s for s in model.sections.values()}
    assert set(secs) == {"rect 400x400", "rect 300x500"}  # 0.4 m -> 400 mm dst.
    assert secs["rect 300x500"].width_mm == 300.0 and secs["rect 300x500"].height_mm == 500.0
    assert len(model.materials) == 1


def test_perletakan_jepit_di_kaki_kolom(model):
    assert {s.node_id for s in model.supports} == {"n1", "n3"}
    for s in model.supports:
        assert all(s.dofs[d] is Restraint.FIXED for d in ("ux", "uy", "uz", "rx", "ry", "rz"))


def test_release(model):
    beam = model.members_of_kind(MemberKind.BEAM)[0]
    assert len(beam.releases) == 1
    r = beam.releases[0]
    assert r.end == "j" and r.dofs["ry"] is Restraint.FREE and r.dofs["rx"] is Restraint.FIXED


# ------------------------------------------------------------------ beban
def _loads(model, **kw):
    return [ld for ld in model.loads if all(getattr(ld, k) == v for k, v in kw.items())]


def test_beban_garis_merata(model):
    # -15000 N/m = -15000 / 1000 = -15 N/mm
    (ld,) = _loads(model, distribution="uniform")
    assert ld.values == (0.0, 0.0, -15.0)
    assert (ld.start_ratio, ld.end_ratio) == (0.0, 1.0)
    assert model.load_cases[ld.case_id].action == "permanent"


def test_beban_garis_trapesium_sebagian(model):
    # 0 -> -8000 N/m = 0 -> -8 N/mm, dari 0.25L ke 0.75L
    (ld,) = _loads(model, distribution="trapezoid")
    assert ld.values == (0.0, 0.0, 0.0) and ld.end_values == (0.0, 0.0, -8.0)
    assert (ld.start_ratio, ld.end_ratio) == (0.25, 0.75)


def test_beban_titik_di_tengah_balok(model):
    # titik (3, 0, 3.5) m pada balok 0..6 m -> rasio 0.5; -20000 N tetap -20000 N
    (ld,) = _loads(model, target="member", distribution="point")
    assert math.isclose(ld.start_ratio, 0.5)
    assert ld.values == (0.0, 0.0, -20000.0)


def test_beban_titik_di_node(model):
    # beban di EndVertex kolom C1 -> node n2
    (ld,) = _loads(model, target="node")
    assert ld.target_id == "n2" and ld.values == (5000.0, 0.0, 0.0)


def test_kombinasi_disalin_apa_adanya(model):
    (c,) = model.combinations.values()
    assert c.category == "ULS"
    fac = list(c.factors.values())
    assert 1.0 in fac and None in fac  # faktor opsional dibiarkan None, tidak ditebak


def test_konversi_kn(raw):
    # bila sumber dalam kN: -15 kN/m = -15000 N / 1000 mm = -15 N/mm
    for e in raw["edgeLoads"]:
        for k in ("startValue", "endValue"):
            e[k]["z"] /= 1000.0
    for p in raw["pointLoads"]:
        for k in p["value"]:
            p["value"][k] /= 1000.0
    m = raw_to_model(raw, SourceUnits(length="m", force="kN", angle="rad", verified=True))
    (ld,) = _loads(m, distribution="uniform")
    assert math.isclose(ld.values[2], -15.0)
    (pt,) = _loads(m, target="node")
    assert math.isclose(pt.values[0], 5000.0)


def test_peringatan_bidang_dilewati(model):
    assert any("anggota bidang" in w for w in model.warnings)


# ------------------------------------------------------------------ penjaga satuan dan format
def test_satuan_belum_diverifikasi_ditolak(raw):
    with pytest.raises(UnitsNotVerified):
        raw_to_model(raw, SourceUnits(length="m", force="N", verified=False))
    m = raw_to_model(raw, SourceUnits(length="m", force="N", verified=False), allow_unverified_units=True)
    assert m.meta["units_verified"] is False
    assert any("BELUM diverifikasi" in w for w in m.warnings)


def test_satuan_gaya_kosong_ditolak_bila_ada_beban(raw):
    with pytest.raises(UnitsError, match="satuan gaya"):
        raw_to_model(raw, SourceUnits(length="m", force=None, verified=True))


def test_sudut_kosong_ditolak_bila_ada_rotasi(raw):
    raw["members"][0]["rotationAngle"] = 0.5
    with pytest.raises(UnitsError, match="sudut"):
        raw_to_model(raw, SourceUnits(length="m", force="N", angle=None, verified=True))


def test_satuan_tidak_didukung():
    with pytest.raises(UnitsError):
        SourceUnits(length="ft")


def test_units_yaml_bawaan_belum_diverifikasi():
    u = SourceUnits.load()
    assert u.verified is False  # sengaja: pengguna wajib memverifikasi


def test_format_salah(raw):
    raw["formatVersion"] = 99
    with pytest.raises(RawFormatError):
        raw_to_model(raw, U_SINTETIS)


def test_anggota_merujuk_node_hilang(raw):
    raw["nodes"] = [n for n in raw["nodes"] if n["nodeId"] != 4]
    with pytest.raises(ModelError, match="node 'n4' tidak ada"):
        raw_to_model(raw, U_SINTETIS)


def test_penampang_kosong(raw):
    raw["members"][2]["crossSection"]["height"] = 0.0
    with pytest.raises(ModelError, match="penampang"):
        raw_to_model(raw, U_SINTETIS)


def test_cli_raw(tmp_path, capsys):
    uf = tmp_path / "units.yaml"
    uf.write_text("verified: true\nlength: m\nforce: N\nangle: rad\n", encoding="utf-8")
    assert main(["--raw", str(SINTETIS), "--units", str(uf)]) == 0
    out = capsys.readouterr().out
    assert "Node      : 4" in out and "L=6000.0 mm" in out
    assert main(["--raw", str(SINTETIS)]) == 2  # units.yaml bawaan belum diverifikasi


# ------------------------------------------------------------------ model mesin langsung
def _mini():
    m = StructuralModel()
    m.nodes = {"a": Node("a", 0, 0, 0), "b": Node("b", 3000, 4000, 0)}
    m.sections = {"S": Section("S", "rect", 200, 300)}
    m.members = {"M": Member("M", "a", "b", MemberKind.BEAM, "S")}
    m.load_cases = {"D": LoadCase("D", "D")}
    return m


def test_model_langsung_panjang_345():
    m = _mini()
    m.validate()
    assert m.member_length_mm("M") == 5000.0  # segitiga 3-4-5


def test_model_rujukan_rusak():
    m = _mini()
    m.loads.append(Load("X", "member", "M", "force", "global", "uniform", (0, 0, -1)))
    m.loads.append(Load("D", "node", "zz", "force", "global", "point", (0, 0, -1)))
    m.members["N"] = Member("N", "a", "a", MemberKind.BEAM, "TIDAK")
    errs = "\n".join(m.validation_errors())
    for frag in ("load case 'X'", "node 'zz'", "node awal dan akhir sama", "penampang 'TIDAK'"):
        assert frag in errs


def test_engine_tidak_mengimpor_archicad():
    import ast
    root = Path(__file__).resolve().parents[1] / "engine"
    for py in root.rglob("*.py"):
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for n in names:
                assert n.split(".")[0] not in ("archicad", "bridge"), f"{py}: import {n}"


# ------------------------------------------------------------------ ekspor nyata
@pytest.mark.archicad
def test_portal_nyata():
    if not NYATA.exists():
        pytest.skip("tests/data/portal_raw.json belum ada (jalankan: python -m bridge.analytical --out tests/data/portal_raw.json)")
    raw = json.loads(NYATA.read_text(encoding="utf-8"))
    u = SourceUnits.load()
    if not u.verified:
        pytest.skip("bridge/units.yaml belum diverifikasi")
    m = raw_to_model(raw, u)
    assert len(m.members_of_kind(MemberKind.COLUMN)) == 2
    assert len(m.members_of_kind(MemberKind.BEAM)) == 1
    assert len(m.supports) >= 2
