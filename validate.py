"""Validator kontrak design_result.json.

Pemakaian:
    python -m contract.validate path/ke/design_result.json [lainnya.json ...]

Urutan pemeriksaan:
1. Versi skema (agar versi tidak dikenal ditolak dengan pesan jelas, bukan
   ratusan galat skema).
2. JSON Schema (`design_result.schema.json`).
3. Rujukan silang yang tidak bisa dinyatakan di JSON Schema:
   - `concrete_ref` / `rebar_ref` merujuk material yang ada dan berjenis benar.
   - id material unik.
   - zona transversal: `start_mm < end_mm` dan tidak melebihi `length_mm`.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA_PATH = Path(__file__).with_name("design_result.schema.json")
SUPPORTED_VERSIONS = ("1.0",)


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def __str__(self) -> str:
        return "valid" if self.ok else "\n".join(f"- {e}" for e in self.errors)


class ContractError(ValueError):
    """Dilempar oleh `validate_or_raise` bila kontrak tidak valid."""


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _path(err_path) -> str:
    parts = [f"[{p}]" if isinstance(p, int) else f".{p}" for p in err_path]
    return "$" + "".join(parts)


def _schema_errors(doc: Any) -> list[str]:
    out: list[str] = []
    errors = sorted(_validator().iter_errors(doc), key=lambda e: list(e.absolute_path))
    for err in errors:
        # Untuk oneOf (bisa bersarang), turun ke galat cabang terdalam agar
        # pesan menunjuk medan yang sebenarnya salah.
        while err.validator == "oneOf" and err.context:
            err = max(err.context, key=lambda e: len(list(e.absolute_path)))
        out.append(f"{_path(err.absolute_path)}: {err.message}")
    return list(dict.fromkeys(out))


def _cross_errors(doc: dict) -> list[str]:
    out: list[str] = []
    mats = doc.get("materials", [])
    ids = [m.get("id") for m in mats]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(f"$.materials: id material '{dup}' ganda")
    kind_of = {m.get("id"): m.get("kind") for m in mats}

    for i, mem in enumerate(doc.get("members", [])):
        base = f"$.members[{i}]"
        for ref_key, want in (("concrete_ref", "concrete"), ("rebar_ref", "rebar")):
            ref = mem.get(ref_key)
            if ref not in kind_of:
                out.append(f"{base}.{ref_key}: material '{ref}' tidak ada di materials")
            elif kind_of[ref] != want:
                out.append(f"{base}.{ref_key}: material '{ref}' berjenis '{kind_of[ref]}', seharusnya '{want}'")
        length = mem.get("length_mm")
        reinf = mem.get("reinforcement", {})
        for j, z in enumerate(reinf.get("transverse", [])):
            s, e = z.get("start_mm"), z.get("end_mm")
            if s is not None and e is not None and s >= e:
                out.append(f"{base}.reinforcement.transverse[{j}]: start_mm ({s}) harus < end_mm ({e})")
            if length is not None and e is not None and e > length:
                out.append(f"{base}.reinforcement.transverse[{j}]: end_mm ({e}) melebihi length_mm ({length})")
        for j, b in enumerate(reinf.get("longitudinal", [])):
            s, e = b.get("start_mm"), b.get("end_mm")
            if (s is None) != (e is None):
                out.append(f"{base}.reinforcement.longitudinal[{j}]: start_mm dan end_mm harus diisi bersama")
            elif s is not None and s >= e:
                out.append(f"{base}.reinforcement.longitudinal[{j}]: start_mm ({s}) harus < end_mm ({e})")
            if length is not None and e is not None and e > length:
                out.append(f"{base}.reinforcement.longitudinal[{j}]: end_mm ({e}) melebihi length_mm ({length})")
    return out


def validate(doc: Any) -> ValidationResult:
    """Validasi dokumen kontrak (dict hasil json.load)."""
    if not isinstance(doc, dict):
        return ValidationResult([f"$: dokumen harus objek JSON, bukan {type(doc).__name__}"])

    if "schema_version" not in doc:
        return ValidationResult(["$.schema_version: medan wajib tidak ada"])
    ver = doc["schema_version"]
    if ver not in SUPPORTED_VERSIONS:
        return ValidationResult([
            f"$.schema_version: versi '{ver}' tidak dikenal; versi yang didukung: {', '.join(SUPPORTED_VERSIONS)}"
        ])

    errors = _schema_errors(doc)
    if not errors:
        errors = _cross_errors(doc)
    return ValidationResult(errors)


def validate_file(path: str | Path) -> ValidationResult:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return ValidationResult([f"{path}: bukan JSON yang sah ({exc})"])
    return validate(doc)


def validate_or_raise(doc: Any) -> None:
    res = validate(doc)
    if not res.ok:
        raise ContractError("Kontrak design_result tidak valid:\n" + str(res))


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("Pemakaian: python -m contract.validate <file.json> [...]", file=sys.stderr)
        return 2
    code = 0
    for p in argv:
        res = validate_file(p)
        print(f"{p}: {'VALID' if res.ok else 'TIDAK VALID'}")
        if not res.ok:
            print(res)
            code = 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
