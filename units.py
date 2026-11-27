"""Konversi satuan ArchiCAD -> satuan mesin (mm, N, N·mm, derajat).

Satu-satunya tempat konversi satuan (CLAUDE.md: konversi hanya di bridge/ dan add-on).
Faktor diambil dari `bridge/units.yaml` yang wajib diverifikasi pengguna.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

DEFAULT_UNITS_FILE = Path(__file__).with_name("units.yaml")

_LENGTH_TO_MM = {"m": 1000.0, "cm": 10.0, "mm": 1.0}
_FORCE_TO_N = {"N": 1.0, "kN": 1000.0}
_ANGLE_TO_DEG = {"deg": 1.0, "rad": 180.0 / math.pi}


class UnitsError(ValueError):
    pass


class UnitsNotVerified(UnitsError):
    pass


@dataclass(frozen=True)
class SourceUnits:
    length: str
    force: Optional[str] = None
    angle: Optional[str] = None
    verified: bool = False
    note: str = ""

    def __post_init__(self):
        if self.length not in _LENGTH_TO_MM:
            raise UnitsError(f"satuan panjang '{self.length}' tidak didukung ({', '.join(_LENGTH_TO_MM)})")
        if self.force is not None and self.force not in _FORCE_TO_N:
            raise UnitsError(f"satuan gaya '{self.force}' tidak didukung ({', '.join(_FORCE_TO_N)})")
        if self.angle is not None and self.angle not in _ANGLE_TO_DEG:
            raise UnitsError(f"satuan sudut '{self.angle}' tidak didukung ({', '.join(_ANGLE_TO_DEG)})")

    @classmethod
    def load(cls, path: str | Path = DEFAULT_UNITS_FILE) -> "SourceUnits":
        d = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        if "length" not in d or d["length"] is None:
            raise UnitsError(f"{path}: 'length' wajib diisi")
        return cls(length=d["length"], force=d.get("force"), angle=d.get("angle"),
                   verified=bool(d.get("verified")), note=str(d.get("verified_note") or ""))

    def as_dict(self) -> dict:
        return {"length": self.length, "force": self.force, "angle": self.angle, "verified": self.verified}

    # ------------------------------------------------------------------ faktor
    @property
    def mm(self) -> float:
        return _LENGTH_TO_MM[self.length]

    @property
    def n(self) -> float:
        if self.force is None:
            raise UnitsError("satuan gaya ArchiCAD belum ditetapkan di units.yaml (force: null)")
        return _FORCE_TO_N[self.force]

    @property
    def deg(self) -> float:
        if self.angle is None:
            raise UnitsError("satuan sudut ArchiCAD belum ditetapkan di units.yaml (angle: null)")
        return _ANGLE_TO_DEG[self.angle]

    # ------------------------------------------------------------------ konversi
    def length_mm(self, v: float) -> float:
        return v * self.mm

    def force_n(self, v: float) -> float:
        return v * self.n

    def moment_nmm(self, v: float) -> float:
        return v * self.n * self.mm

    def line_force_n_per_mm(self, v: float) -> float:
        return v * self.n / self.mm

    def line_moment_nmm_per_mm(self, v: float) -> float:
        return v * self.n

    def angle_deg(self, v: float) -> float:
        return v * self.deg

    def trans_stiffness_n_per_mm(self, v: float) -> float:
        return v * self.n / self.mm

    def rot_stiffness_nmm_per_rad(self, v: float) -> float:
        return v * self.n * self.mm
