"""A0: buktikan jalur Python <-> ArchiCAD dan Python <-> add-on ArchiStruktur.

Pemakaian (ArchiCAD terbuka dengan satu proyek):
    python -m bridge.ping            # cari instans otomatis
    python -m bridge.ping --port 19723

Mencetak: versi ArchiCAD, nama proyek, jumlah balok dan kolom, lalu hasil perintah
add-on ArchiStruktur.Ping (bila add-on termuat).
"""
from __future__ import annotations

import argparse
import json
import sys

from bridge.ac import Archicad, ArchicadError, CommandFailed


def collect(ac: Archicad) -> dict:
    info = ac.product_info()
    out: dict = {
        "port": ac.port,
        "archicad_version": info.get("version"),
        "archicad_build": info.get("buildNumber"),
        "archicad_language": info.get("languageCode"),
        "beam_count": ac.count_elements("Beam"),
        "column_count": ac.count_elements("Column"),
        "project_name": None,
        "addon_ping": None,
        "addon_error": None,
    }
    try:
        if ac.is_addon_command_available("Ping"):
            ping = ac.addon_command("Ping")
            out["addon_ping"] = ping
            out["project_name"] = (ping or {}).get("projectName") or None
        else:
            out["addon_error"] = "Perintah ArchiStruktur.Ping tidak tersedia: add-on belum dimuat."
    except CommandFailed as exc:
        out["addon_error"] = str(exc)
    return out


def format_report(d: dict) -> str:
    lines = [
        f"ArchiCAD   : versi {d['archicad_version']} build {d['archicad_build']} ({d['archicad_language']}), port {d['port']}",
        f"Proyek     : {d['project_name'] or '(tidak diketahui: butuh add-on ArchiStruktur, atau proyek belum disimpan)'}",
        f"Balok      : {d['beam_count']}",
        f"Kolom      : {d['column_count']}",
    ]
    if d["addon_ping"] is not None:
        lines.append("Add-on Ping: " + json.dumps(d["addon_ping"], ensure_ascii=False))
    else:
        lines.append(f"Add-on Ping: GAGAL - {d['addon_error']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--json", action="store_true", help="cetak sebagai JSON")
    args = ap.parse_args(argv)
    try:
        ac = Archicad.connect(args.port)
        data = collect(ac)
    except ArchicadError as exc:
        print(f"GALAT: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else format_report(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
