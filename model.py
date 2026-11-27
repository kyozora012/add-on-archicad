"""Struktur data model analitik, netral bahan.

Satuan internal (wajib, sesuai CLAUDE.md):
    panjang  mm
    gaya     N
    momen    N·mm
    beban garis N/mm
    tegangan MPa
    sudut    derajat

Modul ini murni Python: tidak mengimpor ArchiCAD, `archicad`, atau `bridge`.
Bahan hanya diwakili parameter (`Material.params`), tanpa logika bahan.
Tidak ada angka standar (SNI) di sini.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ModelError(ValueError):
    """Model tidak konsisten (rujukan hilang, penampang kosong, dsb.)."""


class MemberKind(str, Enum):
    BEAM = "beam"
    COLUMN = "column"
    OTHER = "other"


class Restraint(str, Enum):
    """Kondisi satu derajat kebebasan perletakan atau ujung anggota."""
    FREE = "free"
    FIXED = "fixed"
    SPRING = "spring"
    # Varian satu arah (hanya tekan/tarik) dari ArchiCAD dipertahankan apa adanya,
    # karena analisa linier tidak menanganinya; mesin analisa wajib menolak atau memberi peringatan.
    FIXED_COMPRESSION_ONLY = "fixed_compression_only"
    FIXED_TENSION_ONLY = "fixed_tension_only"
    SPRING_COMPRESSION_ONLY = "spring_compression_only"
    SPRING_TENSION_ONLY = "spring_tension_only"


DOF_NAMES = ("ux", "uy", "uz", "rx", "ry", "rz")


@dataclass(frozen=True)
class Node:
    id: str
    x_mm: float
    y_mm: float
    z_mm: float

    def distance_to(self, other: "Node") -> float:
        return math.dist((self.x_mm, self.y_mm, self.z_mm), (other.x_mm, other.y_mm, other.z_mm))


@dataclass
class Material:
    """Material netral bahan. `kind` hanya label (misal 'concrete'); angka ada di `params`."""
    id: str
    name: str = ""
    kind: Optional[str] = None
    params: dict[str, float] = field(default_factory=dict)


@dataclass
class Section:
    """Penampang. Untuk 'rect', `width_mm` dan `height_mm` mengikuti penamaan ArchiCAD
    (width, height pada API_AnalyticalCrossSection). Pemetaan ke b/h desain dilakukan
    modul desain, bukan di sini."""
    id: str
    shape: str  # 'rect', 'circle', 'attribute', 'custom'
    width_mm: Optional[float] = None
    height_mm: Optional[float] = None
    name: str = ""

    def is_defined(self) -> bool:
        if self.shape == "rect":
            return bool(self.width_mm and self.height_mm and self.width_mm > 0 and self.height_mm > 0)
        if self.shape == "circle":
            d = self.width_mm or self.height_mm
            return bool(d and d > 0)
        return False


@dataclass
class EndRelease:
    """Release pada satu ujung anggota (`end` = 'i' atau 'j'). Nilai pegas dalam satuan
    mesin: N/mm (translasi), N·mm/rad (rotasi)."""
    end: str
    dofs: dict[str, Restraint]
    stiffness: dict[str, float] = field(default_factory=dict)


@dataclass
class Member:
    id: str
    node_i: str
    node_j: str
    kind: MemberKind
    section_id: str
    material_id: Optional[str] = None
    element_guid: Optional[str] = None
    rotation_deg: float = 0.0
    ecc_y_mm: float = 0.0
    ecc_z_mm: float = 0.0
    local_y: Optional[tuple[float, float, float]] = None
    local_z: Optional[tuple[float, float, float]] = None
    releases: list[EndRelease] = field(default_factory=list)


@dataclass
class Support:
    node_id: str
    dofs: dict[str, Restraint]
    stiffness: dict[str, float] = field(default_factory=dict)
    coordinate_system: str = "global"
    source_guid: Optional[str] = None


@dataclass
class LoadCase:
    id: str
    name: str
    action: str = ""      # 'permanent', 'variable', 'accidental' (dari ArchiCAD)
    load_type: str = ""   # 'selfweight', 'static', ...
    group_id: Optional[str] = None


@dataclass
class Load:
    """Satu beban.

    target='node'   : gaya/momen terpusat di node `target_id`; `values` = (x, y, z).
    target='member' : beban pada anggota `target_id`.
        distribution='point'   : terpusat pada posisi `start_ratio` (0..1 dari node_i); `values`.
        distribution='uniform' : merata `values` dari `start_ratio` ke `end_ratio`.
        distribution='trapezoid': linier `values` -> `end_values`.
    `kind`: 'force' (N atau N/mm) atau 'moment' (N·mm atau N·mm/mm).
    `coordinate_system`: 'global' atau 'local'.
    """
    case_id: str
    target: str
    target_id: str
    kind: str
    coordinate_system: str
    distribution: str
    values: tuple[float, float, float]
    end_values: Optional[tuple[float, float, float]] = None
    start_ratio: float = 0.0
    end_ratio: float = 1.0
    source_guid: Optional[str] = None


@dataclass
class LoadCombination:
    """Kombinasi dari ArchiCAD. Faktor disalin apa adanya; tidak ada faktor SNI di sini."""
    id: str
    name: str
    category: str = ""
    factors: dict[str, Optional[float]] = field(default_factory=dict)
    multipliers: dict[str, float] = field(default_factory=dict)


@dataclass
class StructuralModel:
    nodes: dict[str, Node] = field(default_factory=dict)
    members: dict[str, Member] = field(default_factory=dict)
    sections: dict[str, Section] = field(default_factory=dict)
    materials: dict[str, Material] = field(default_factory=dict)
    supports: list[Support] = field(default_factory=list)
    load_cases: dict[str, LoadCase] = field(default_factory=dict)
    loads: list[Load] = field(default_factory=list)
    combinations: dict[str, LoadCombination] = field(default_factory=dict)
    units: dict[str, str] = field(default_factory=lambda: {
        "length": "mm", "force": "N", "moment": "N·mm", "line_load": "N/mm", "stress": "MPa", "angle": "deg"})
    meta: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ util
    def member_length_mm(self, member_id: str) -> float:
        m = self.members[member_id]
        return self.nodes[m.node_i].distance_to(self.nodes[m.node_j])

    def members_of_kind(self, kind: MemberKind) -> list[Member]:
        return [m for m in self.members.values() if m.kind == kind]

    # ------------------------------------------------------------------ validasi
    def validation_errors(self, min_length_mm: float = 1e-6) -> list[str]:
        e: list[str] = []
        if self.units.get("length") != "mm" or self.units.get("force") != "N":
            e.append(f"satuan model harus mm dan N, bukan {self.units}")
        for mid, m in self.members.items():
            for end in (m.node_i, m.node_j):
                if end not in self.nodes:
                    e.append(f"anggota {mid}: node '{end}' tidak ada")
            if m.node_i == m.node_j:
                e.append(f"anggota {mid}: node awal dan akhir sama")
            elif m.node_i in self.nodes and m.node_j in self.nodes and self.member_length_mm(mid) <= min_length_mm:
                e.append(f"anggota {mid}: panjang nol")
            sec = self.sections.get(m.section_id)
            if sec is None:
                e.append(f"anggota {mid}: penampang '{m.section_id}' tidak ada")
            elif not sec.is_defined():
                e.append(f"anggota {mid}: penampang '{m.section_id}' kosong atau tidak didukung ({sec.shape})")
            if m.material_id is not None and m.material_id not in self.materials:
                e.append(f"anggota {mid}: material '{m.material_id}' tidak ada")
            for r in m.releases:
                if r.end not in ("i", "j"):
                    e.append(f"anggota {mid}: ujung release '{r.end}' tidak dikenal")
        for i, s in enumerate(self.supports):
            if s.node_id not in self.nodes:
                e.append(f"perletakan[{i}]: node '{s.node_id}' tidak ada")
            bad = set(s.dofs) - set(DOF_NAMES)
            if bad:
                e.append(f"perletakan[{i}]: DOF tidak dikenal {sorted(bad)}")
        for i, ld in enumerate(self.loads):
            if ld.case_id not in self.load_cases:
                e.append(f"beban[{i}]: load case '{ld.case_id}' tidak ada")
            pool = self.nodes if ld.target == "node" else self.members if ld.target == "member" else None
            if pool is None:
                e.append(f"beban[{i}]: target '{ld.target}' tidak dikenal")
            elif ld.target_id not in pool:
                e.append(f"beban[{i}]: {ld.target} '{ld.target_id}' tidak ada")
            if not (0.0 <= ld.start_ratio <= ld.end_ratio <= 1.0):
                e.append(f"beban[{i}]: rasio posisi {ld.start_ratio}..{ld.end_ratio} di luar 0..1")
        for cid, c in self.combinations.items():
            for lc in c.factors:
                if lc not in self.load_cases:
                    e.append(f"kombinasi {cid}: load case '{lc}' tidak ada")
        return e

    def validate(self) -> None:
        errs = self.validation_errors()
        if errs:
            raise ModelError("Model tidak valid:\n" + "\n".join(f"- {x}" for x in errs))
