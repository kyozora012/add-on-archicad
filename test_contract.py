"""Uji validator kontrak design_result."""
import copy
import json
from pathlib import Path

import pytest

from contract.validate import ContractError, main, validate, validate_or_raise

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = sorted((ROOT / "contract" / "examples").glob("*.json"))


def _load(name: str) -> dict:
    return json.loads((ROOT / "contract" / "examples" / name).read_text(encoding="utf-8"))


@pytest.fixture
def balok():
    return _load("balok-contoh.json")


def test_ada_dua_contoh():
    assert {p.name for p in EXAMPLES} >= {"balok-contoh.json", "kolom-contoh.json"}


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_contoh_valid(path):
    res = validate(json.loads(path.read_text(encoding="utf-8")))
    assert res.ok, str(res)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_contoh_ditandai_ilustrasi(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert "BUKAN HASIL DESAIN" in doc["_catatan"]


def _assert_gagal(doc, *potongan):
    res = validate(doc)
    assert not res.ok
    teks = str(res)
    for p in potongan:
        assert p in teks, f"pesan tidak memuat {p!r}:\n{teks}"


def test_medan_hilang(balok):
    del balok["members"][0]["cover_mm"]
    _assert_gagal(balok, "$.members[0]", "cover_mm")


def test_tipe_salah(balok):
    balok["members"][0]["section"]["b_mm"] = "300"
    _assert_gagal(balok, "$.members[0].section.b_mm", "not of type")


def test_satuan_salah(balok):
    balok["project"]["units"]["length"] = "m"
    _assert_gagal(balok, "$.project.units.length", "'mm'")


def test_versi_tidak_dikenal(balok):
    balok["schema_version"] = "2.0"
    _assert_gagal(balok, "versi '2.0' tidak dikenal")


def test_versi_hilang(balok):
    del balok["schema_version"]
    _assert_gagal(balok, "$.schema_version")


def test_rujukan_material_tidak_ada(balok):
    balok["members"][0]["concrete_ref"] = "TIDAK-ADA"
    _assert_gagal(balok, "concrete_ref", "TIDAK-ADA")


def test_rujukan_material_jenis_salah(balok):
    balok["members"][0]["concrete_ref"] = "R-ILUSTRASI"
    _assert_gagal(balok, "seharusnya 'concrete'")


def test_status_aman_ditolak(balok):
    balok["members"][0]["checks"][0]["status"] = "aman"
    _assert_gagal(balok, "status")


def test_zona_terbalik(balok):
    z = balok["members"][0]["reinforcement"]["transverse"][0]
    z["start_mm"], z["end_mm"] = 1000, 500
    _assert_gagal(balok, "start_mm (1000) harus < end_mm (500)")


def test_zona_melebihi_panjang(balok):
    balok["members"][0]["reinforcement"]["transverse"][-1]["end_mm"] = 7000
    _assert_gagal(balok, "melebihi length_mm")


def test_medan_asing_ditolak(balok):
    balok["members"][0]["phi"] = 0.9
    _assert_gagal(balok, "phi")


def test_disclaimer_wajib(balok):
    del balok["disclaimer"]
    _assert_gagal(balok, "disclaimer")


def test_bukan_objek():
    _assert_gagal([1, 2], "objek JSON")


def test_validate_or_raise(balok):
    validate_or_raise(balok)
    rusak = copy.deepcopy(balok)
    rusak["schema_version"] = "9"
    with pytest.raises(ContractError, match="tidak dikenal"):
        validate_or_raise(rusak)


def test_cli(tmp_path, capsys):
    assert main([str(p) for p in EXAMPLES]) == 0
    jelek = tmp_path / "jelek.json"
    jelek.write_text("{bukan json", encoding="utf-8")
    assert main([str(jelek)]) == 1
    assert "bukan JSON" in capsys.readouterr().out
