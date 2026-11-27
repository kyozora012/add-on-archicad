"""A1: ambil Analytical Model dari ArchiCAD dan ubah ke `engine.core.model.StructuralModel`.

Pemakaian (ArchiCAD terbuka, add-on ArchiStruktur termuat):
    python -m bridge.analytical --out tests/data/portal_raw.json
    python -m bridge.analytical --raw tests/data/portal_raw.json          # tanpa ArchiCAD

Format masukan: keluaran `ArchiStruktur.GetAnalyticalModel` (formatVersion 1),
lihat addon-analisa/README.md. Semua konversi satuan memakai bridge/units.py.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from bridge.units import DEFAULT_UNITS_FILE, SourceUnits, UnitsError, UnitsNotVerified
from engine.core.model import (
    EndRelease, Load, LoadCase, LoadCombination, Material, Member, MemberKind, ModelError, Node,
    Restraint, Section, StructuralModel, Support,
)

RAW_FORMAT = "archi-struktur/analytical-raw"
RAW_FORMAT_VERSIONS = (1,)
NODE_MATCH_TOL_MM = 1.0  # toleransi geometri pencocokan koordinat ke node (bukan angka standar)

_RIGIDITY = {
    "Free": Restraint.FREE,
    "Rigid": Restraint.FIXED,
    "Custom": Restraint.SPRING,
    "RigidCompressionOnly": Restraint.FIXED_COMPRESSION_ONLY,
    "RigidTensionOnly": Restraint.FIXED_TENSION_ONLY,
    "CustomCompressionOnly": Restraint.SPRING_COMPRESSION_ONLY,
    "CustomTensionOnly": Restraint.SPRING_TENSION_ONLY,
}
_SPRINGS = {Restraint.SPRING, Restraint.SPRING_COMPRESSION_ONLY, Restraint.SPRING_TENSION_ONLY}
_MEMBER_KIND = {"Beam": MemberKind.BEAM, "Column": MemberKind.COLUMN}
_SHAPE = {"Rectangle": "rect", "Circle": "circle", "Attribute": "attribute", "Custom": "custom"}


class RawFormatError(ValueError):
    pass


# ---------------------------------------------------------------------- ambil dari ArchiCAD
def fetch_raw(ac, model_variation_guid: Optional[str] = None) -> dict:
    """Panggil ArchiStruktur.GetAnalyticalModel. `ac` adalah bridge.ac.Archicad."""
    params = {"modelVariationGuid": model_variation_guid} if model_variation_guid else None
    raw = ac.addon_command("GetAnalyticalModel", params)
    raw["_capture"] = {"captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "port": ac.port}
    return raw


def save_raw(raw: dict, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


# ---------------------------------------------------------------------- konversi
def _xyz(d: dict) -> tuple[float, float, float]:
    return (float(d["x"]), float(d["y"]), float(d["z"]))


def _restraints(values: dict, keys: list[tuple[str, str, str]], u: SourceUnits, rot_dofs: set[str]):
    dofs: dict[str, Restraint] = {}
    stiff: dict[str, float] = {}
    for dof, tkey, vkey in keys:
        name = values.get(tkey)
        if name not in _RIGIDITY:
            raise RawFormatError(f"jenis kekakuan '{name}' tidak dikenal pada {tkey}")
        r = _RIGIDITY[name]
        dofs[dof] = r
        if r in _SPRINGS:
            v = float(values.get(vkey, 0.0))
            stiff[dof] = u.rot_stiffness_nmm_per_rad(v) if dof in rot_dofs else u.trans_stiffness_n_per_mm(v)
    return dofs, stiff


_SUPPORT_KEYS = [("ux", "xType", "xValue"), ("uy", "yType", "yValue"), ("uz", "zType", "zValue"),
                 ("rx", "rxType", "rxValue"), ("ry", "ryType", "ryValue"), ("rz", "rzType", "rzValue")]
_RELEASE_KEYS = [("ux", "ux", "stiffnessX"), ("uy", "uy", "stiffnessY"), ("uz", "uz", "stiffnessZ"),
                 ("rx", "fix", "stiffnessFix"), ("ry", "fiy", "stiffnessFiy"), ("rz", "fiz", "stiffnessFiz")]
_ROT = {"rx", "ry", "rz"}


def _project_ratio(model: StructuralModel, member: Member, xyz_mm: tuple[float, float, float]) -> tuple[float, float]:
    """Proyeksi titik ke sumbu anggota. Mengembalikan (rasio 0..1, jarak tegak lurus mm)."""
    a = model.nodes[member.node_i]
    b = model.nodes[member.node_j]
    ab = (b.x_mm - a.x_mm, b.y_mm - a.y_mm, b.z_mm - a.z_mm)
    ap = (xyz_mm[0] - a.x_mm, xyz_mm[1] - a.y_mm, xyz_mm[2] - a.z_mm)
    L2 = sum(c * c for c in ab)
    t = sum(p * q for p, q in zip(ab, ap)) / L2
    foot = tuple(a_ + t * d for a_, d in zip((a.x_mm, a.y_mm, a.z_mm), ab))
    return t, math.dist(foot, xyz_mm)


def _node_at(model: StructuralModel, xyz_mm: tuple[float, float, float]) -> Optional[str]:
    best, best_d = None, NODE_MATCH_TOL_MM
    for nid, n in model.nodes.items():
        d = math.dist((n.x_mm, n.y_mm, n.z_mm), xyz_mm)
        if d <= best_d:
            best, best_d = nid, d
    return best


def _vertex_node(model: StructuralModel, part: dict) -> Optional[str]:
    m = model.members.get(part.get("memberElemGuid", ""))
    if m is None:
        return None
    return {"BegVertex": m.node_i, "EndVertex": m.node_j}.get(part.get("partRefType"))


def raw_to_model(raw: dict, units: SourceUnits, allow_unverified_units: bool = False) -> StructuralModel:
    """Ubah keluaran mentah add-on menjadi StructuralModel (mm, N). Tidak ada analisa di sini."""
    if raw.get("format") != RAW_FORMAT or raw.get("formatVersion") not in RAW_FORMAT_VERSIONS:
        raise RawFormatError(
            f"format mentah tidak dikenal: {raw.get('format')} v{raw.get('formatVersion')}; "
            f"diharapkan {RAW_FORMAT} v{RAW_FORMAT_VERSIONS}")
    if not units.verified and not allow_unverified_units:
        raise UnitsNotVerified(
            "Satuan ArchiCAD belum diverifikasi (bridge/units.yaml: verified: false). "
            "Verifikasi dengan model uji berukuran diketahui, atau pakai --allow-unverified-units untuk percobaan.")

    u = units
    model = StructuralModel()
    model.meta = {
        "source": "ArchiCAD Analytical Model",
        "archicad": raw.get("archicad"),
        "project_name": raw.get("projectName"),
        "analytical_model_guid": raw.get("analyticalModelGuid"),
        "addon": {"name": raw.get("addOnName"), "version": raw.get("addOnVersion")},
        "source_units": u.as_dict(),
        "units_verified": u.verified,
        "skipped": raw.get("skipped", {}),
        "capture": raw.get("_capture"),
    }
    if not u.verified:
        model.warnings.append("Satuan sumber BELUM diverifikasi; angka hasil konversi tidak boleh dipakai untuk desain.")
    model.warnings.extend(f"[add-on] {w}" for w in raw.get("warnings", []))
    sk = raw.get("skipped", {})
    for key, label in (("surfaceMembers", "anggota bidang (pelat/dinding)"), ("surfaceLoads", "beban bidang"), ("links", "link analitik")):
        if sk.get(key):
            model.warnings.append(f"{sk[key]} {label} tidak diekspor ke mesin.")

    # node
    for n in raw.get("nodes", []):
        nid = f"n{n['nodeId']}"
        x, y, z = _xyz(n["coord"])
        model.nodes[nid] = Node(nid, u.length_mm(x), u.length_mm(y), u.length_mm(z))

    # penampang, material, anggota
    sec_key_to_id: dict[tuple, str] = {}
    for m in raw.get("members", []):
        guid = m["elemGuid"]
        kind = _MEMBER_KIND.get(m.get("memberType"), MemberKind.OTHER)
        if kind is MemberKind.OTHER:
            model.warnings.append(f"anggota {guid}: jenis '{m.get('memberType')}' diperlakukan sebagai 'other'.")
        cs = m["crossSection"]
        shape = _SHAPE.get(cs.get("type"), "custom")
        w = u.length_mm(float(cs.get("width", 0.0)))
        h = u.length_mm(float(cs.get("height", 0.0)))
        key = (shape, round(w, 6), round(h, 6), cs.get("profileAttrIndex") if shape in ("attribute", "custom") else None)
        if key not in sec_key_to_id:
            sid = f"S{len(sec_key_to_id) + 1}"
            name = f"{shape} {w:g}x{h:g}" if shape == "rect" else f"{shape} {cs.get('profileAttrIndex', '')}".strip()
            sec_key_to_id[key] = sid
            model.sections[sid] = Section(sid, shape, w, h, name=name)
            if shape not in ("rect", "circle"):
                model.warnings.append(f"penampang {sid} ({shape}) belum didukung mesin.")
        mats = cs.get("materials", [])
        mat_id = None
        if mats:
            mm = mats[0]
            mat_id = f"M{mm.get('attrIndex')}"
            model.materials.setdefault(mat_id, Material(mat_id, name=mm.get("name", "")))
            if len(mats) > 1:
                model.warnings.append(f"anggota {guid}: {len(mats)} material pada penampang; hanya yang pertama dipakai.")
        rot = float(m.get("rotationAngle", 0.0))
        if rot != 0.0 and u.angle is None:
            raise UnitsError(f"anggota {guid} punya rotationAngle={rot} tetapi satuan sudut belum ditetapkan di units.yaml")
        if m.get("internalNodeIds"):
            model.warnings.append(f"anggota {guid}: node internal {m['internalNodeIds']} belum dipakai untuk membagi anggota.")
        model.members[guid] = Member(
            id=guid, node_i=f"n{m['begNodeId']}", node_j=f"n{m['endNodeId']}", kind=kind,
            section_id=sec_key_to_id[key], material_id=mat_id, element_guid=guid,
            rotation_deg=u.angle_deg(rot) if rot != 0.0 else 0.0,
            ecc_y_mm=u.length_mm(float(m.get("ey", 0.0))), ecc_z_mm=u.length_mm(float(m.get("ez", 0.0))),
            local_y=_xyz(m["eyVector"]) if "eyVector" in m else None,
            local_z=_xyz(m["ezVector"]) if "ezVector" in m else None,
        )

    # Rujukan node harus utuh sebelum geometri dipakai (proyeksi beban, perletakan).
    node_errs = [e for e in model.validation_errors() if "node" in e]
    if node_errs:
        raise ModelError("Model tidak valid:\n" + "\n".join(f"- {x}" for x in node_errs))

    # release ujung anggota
    for r in raw.get("releases", []):
        mem = model.members.get(r["memberElemGuid"])
        end = {"BegVertex": "i", "EndVertex": "j"}.get(r["partRef"].get("partRefType"))
        if mem is None or end is None:
            model.warnings.append(f"release pada {r['memberElemGuid']} ({r['partRef'].get('partRefType')}) dilewati.")
            continue
        dofs, stiff = _restraints(r, _RELEASE_KEYS, u, _ROT)
        mem.releases.append(EndRelease(end, dofs, stiff))

    # perletakan
    for s in raw.get("supports", []):
        if s.get("supportType") != "Point":
            model.warnings.append(f"perletakan {s['elemGuid']} berjenis {s.get('supportType')} belum didukung; dilewati.")
            continue
        node_id = _vertex_node(model, s.get("partRef", {}))
        if node_id is None and s.get("coordinates"):
            xyz = tuple(u.length_mm(c) for c in _xyz(s["coordinates"][0]))
            node_id = _node_at(model, xyz)
        if node_id is None:
            model.warnings.append(f"perletakan {s['elemGuid']}: tidak dapat dipetakan ke node; dilewati.")
            continue
        dofs, stiff = _restraints(s["values"], _SUPPORT_KEYS, u, _ROT)
        model.supports.append(Support(node_id, dofs, stiff, s.get("coordinateSystem", "Global").lower(), s["elemGuid"]))

    # load case dan kombinasi
    for lc in raw.get("loadCases", []):
        model.load_cases[lc["guid"]] = LoadCase(lc["guid"], lc.get("name", ""), lc.get("actionType", "").lower(),
                                                lc.get("loadType", "").lower(), lc.get("loadGroupGuid"))
    for c in raw.get("loadCombinations", []):
        combo = LoadCombination(c["guid"], c.get("name", ""), c.get("category", ""))
        for f in c.get("loadFactors", []):
            combo.factors[f["loadCaseGuid"]] = f.get("factor")
            combo.multipliers[f["loadCaseGuid"]] = float(f.get("multiplier", 1.0))
        model.combinations[c["guid"]] = combo

    # beban
    has_loads = bool(raw.get("pointLoads") or raw.get("edgeLoads"))
    if has_loads and u.force is None:
        raise UnitsError("model berisi beban tetapi satuan gaya ArchiCAD belum ditetapkan di units.yaml (force: null)")

    for p in raw.get("pointLoads", []):
        is_moment = p.get("forceType") == "Moment"
        conv = u.moment_nmm if is_moment else u.force_n
        vals = tuple(conv(v) for v in _xyz(p["value"]))
        base = dict(case_id=p["loadCaseGuid"], kind="moment" if is_moment else "force",
                    coordinate_system=p.get("coordinateSystem", "Global").lower(), values=vals, source_guid=p["elemGuid"])
        node_id = _vertex_node(model, p.get("partRef", {}))
        xyz = tuple(u.length_mm(c) for c in _xyz(p["coordinate"])) if "coordinate" in p else None
        if node_id is None and xyz is not None:
            node_id = _node_at(model, xyz)
        if node_id is not None:
            model.loads.append(Load(target="node", target_id=node_id, distribution="point", **base))
            continue
        mem = model.members.get(p.get("partRef", {}).get("memberElemGuid", ""))
        if mem is not None and xyz is not None:
            t, off = _project_ratio(model, mem, xyz)
            if 0.0 <= t <= 1.0 and off <= NODE_MATCH_TOL_MM:
                model.loads.append(Load(target="member", target_id=mem.id, distribution="point",
                                        start_ratio=t, end_ratio=t, **base))
                continue
        model.warnings.append(f"beban titik {p['elemGuid']}: posisi tidak dapat dipetakan; dilewati.")

    for e in raw.get("edgeLoads", []):
        part = e.get("partRef", {})
        mem = model.members.get(part.get("memberElemGuid", ""))
        ptype = part.get("partRefType")
        if mem is None or ptype not in ("Edge", "RatioEdge"):
            model.warnings.append(f"beban garis {e['elemGuid']} ({ptype}) belum didukung; dilewati.")
            continue
        r0, r1 = (float(part.get("ratioStart", 0.0)), float(part.get("ratioEnd", 1.0))) if ptype == "RatioEdge" else (0.0, 1.0)
        is_moment = e.get("forceType") == "Moment"
        conv = u.line_moment_nmm_per_mm if is_moment else u.line_force_n_per_mm
        dist = {"Uniform": "uniform", "Trapezoid": "trapezoid"}.get(e.get("distribution"), "uniform")
        v0 = tuple(conv(v) for v in _xyz(e["startValue"]))
        v1 = tuple(conv(v) for v in _xyz(e["endValue"]))
        model.loads.append(Load(
            case_id=e["loadCaseGuid"], target="member", target_id=mem.id, kind="moment" if is_moment else "force",
            coordinate_system=e.get("coordinateSystem", "Global").lower(), distribution=dist,
            values=v0, end_values=v1 if dist == "trapezoid" else None, start_ratio=r0, end_ratio=r1,
            source_guid=e["elemGuid"]))

    model.validate()
    return model


def summarize(model: StructuralModel) -> str:
    lines = [
        f"Proyek    : {model.meta.get('project_name')}",
        f"Satuan    : sumber {model.meta['source_units']} -> mesin mm, N",
        f"Node      : {len(model.nodes)}",
        f"Anggota   : {len(model.members)} (balok {len(model.members_of_kind(MemberKind.BEAM))}, "
        f"kolom {len(model.members_of_kind(MemberKind.COLUMN))})",
    ]
    for mid, m in model.members.items():
        sec = model.sections[m.section_id]
        lines.append(f"  {m.kind.value:6s} {mid}  L={model.member_length_mm(mid):.1f} mm  {sec.name}")
    lines += [
        f"Perletakan: {len(model.supports)}",
        f"Load case : {len(model.load_cases)}  beban: {len(model.loads)}  kombinasi: {len(model.combinations)}",
    ]
    if model.warnings:
        lines.append("Peringatan:")
        lines += [f"  - {w}" for w in model.warnings]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Ambil dan konversi Analytical Model ArchiCAD.")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--raw", help="baca JSON mentah dari berkas (tanpa ArchiCAD)")
    src.add_argument("--port", type=int, help="port ArchiCAD")
    ap.add_argument("--out", help="simpan JSON mentah dari ArchiCAD ke berkas ini")
    ap.add_argument("--variation", help="GUID variasi model (opsional)")
    ap.add_argument("--units", default=str(DEFAULT_UNITS_FILE))
    ap.add_argument("--allow-unverified-units", action="store_true")
    args = ap.parse_args(argv)

    try:
        if args.raw:
            raw = json.loads(Path(args.raw).read_text(encoding="utf-8"))
        else:
            from bridge.ac import Archicad
            raw = fetch_raw(Archicad.connect(args.port), args.variation)
            if args.out:
                print(f"JSON mentah disimpan: {save_raw(raw, args.out)}")
        model = raw_to_model(raw, SourceUnits.load(args.units), args.allow_unverified_units)
    except Exception as exc:  # pesan jelas untuk pengguna CLI
        print(f"GALAT: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(summarize(model))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
