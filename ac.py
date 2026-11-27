"""Klien kecil ke JSON API ArchiCAD (HTTP lokal).

Hanya modul `bridge/` yang boleh berbicara dengan ArchiCAD. Mesin (`engine/`) tidak
mengimpor modul ini.

Format kabel diverifikasi dari paket pip `archicad` 30.3000
(`archicad/releases/ac30/b3000commands.py`):

- permintaan: POST http://127.0.0.1:<port>  body {"command": "API.<Nama>", "parameters": {...}}
- jawaban:    {"succeeded": true, "result": {...}} atau {"succeeded": false, "error": {...}}
- port ArchiCAD: 19723..19743 (`ACConnection._port_range`)
- perintah add-on: "API.ExecuteAddOnCommand" dengan
  {"addOnCommandId": {"commandNamespace", "commandName"}, "addOnCommandParameters": {...}},
  hasil di result["addOnCommandResponse"].

Modul ini memakai urllib langsung (bukan paket `archicad`) agar bisa diuji tanpa ArchiCAD
dan agar ArchiCAD yang tidak berjalan menghasilkan pesan jelas, bukan `None`.
"""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable

PORT_RANGE = range(19723, 19744)
ADDON_NAMESPACE = "ArchiStruktur"
DEFAULT_TIMEOUT_S = 2.0
COMMAND_TIMEOUT_S = 120.0


class ArchicadError(RuntimeError):
    """Galat umum komunikasi dengan ArchiCAD."""


class ArchicadNotRunning(ArchicadError):
    pass


class MultipleInstances(ArchicadError):
    def __init__(self, ports: list[int]):
        self.ports = ports
        super().__init__(
            f"Ditemukan {len(ports)} instans ArchiCAD (port {', '.join(map(str, ports))}). "
            "Tutup yang tidak dipakai, atau pilih satu dengan --port."
        )


class CommandFailed(ArchicadError):
    def __init__(self, command: str, error: Any):
        self.command = command
        self.error = error
        super().__init__(f"Perintah {command} gagal: {error}")


def _post(port: int, payload: dict, timeout: float) -> dict:
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (localhost saja)
        return json.loads(resp.read().decode("utf-8"))


def probe(port: int, timeout: float = DEFAULT_TIMEOUT_S) -> bool:
    """True bila ada ArchiCAD yang menjawab API.IsAlive di port ini."""
    try:
        res = _post(port, {"command": "API.IsAlive"}, timeout)
    except (urllib.error.URLError, ConnectionError, socket.timeout, TimeoutError, OSError, ValueError):
        return False
    return bool(res.get("succeeded")) and bool(res.get("result", {}).get("isAlive"))


def find_ports(ports: Iterable[int] = PORT_RANGE, timeout: float = DEFAULT_TIMEOUT_S) -> list[int]:
    return [p for p in ports if probe(p, timeout)]


@dataclass
class Archicad:
    port: int
    timeout: float = COMMAND_TIMEOUT_S

    @classmethod
    def connect(cls, port: int | None = None, ports: Iterable[int] = PORT_RANGE) -> "Archicad":
        """Sambung ke satu instans. Galat jelas bila tidak ada atau lebih dari satu."""
        if port is not None:
            if not probe(port):
                raise ArchicadNotRunning(f"Tidak ada ArchiCAD yang menjawab di port {port}.")
            return cls(port)
        found = find_ports(ports)
        if not found:
            raise ArchicadNotRunning(
                "ArchiCAD tidak ditemukan (port 19723-19743). Buka ArchiCAD beserta proyeknya, lalu coba lagi."
            )
        if len(found) > 1:
            raise MultipleInstances(found)
        return cls(found[0])

    def command(self, name: str, parameters: dict | None = None) -> Any:
        payload: dict[str, Any] = {"command": name}
        if parameters is not None:
            payload["parameters"] = parameters
        try:
            res = _post(self.port, payload, self.timeout)
        except urllib.error.URLError as exc:
            raise ArchicadNotRunning(f"Koneksi ke ArchiCAD (port {self.port}) terputus: {exc}") from exc
        if not res.get("succeeded"):
            raise CommandFailed(name, res.get("error"))
        return res.get("result")

    def addon_command(self, name: str, parameters: dict | None = None, namespace: str = ADDON_NAMESPACE) -> Any:
        params: dict[str, Any] = {"addOnCommandId": {"commandNamespace": namespace, "commandName": name}}
        if parameters is not None:
            params["addOnCommandParameters"] = parameters
        try:
            result = self.command("API.ExecuteAddOnCommand", params)
        except CommandFailed as exc:
            raise CommandFailed(f"{namespace}.{name}", exc.error) from exc
        response = (result or {}).get("addOnCommandResponse")
        if isinstance(response, dict) and "error" in response:
            raise CommandFailed(f"{namespace}.{name}", response["error"])
        return response

    def is_addon_command_available(self, name: str, namespace: str = ADDON_NAMESPACE) -> bool:
        res = self.command(
            "API.IsAddOnCommandAvailable",
            {"addOnCommandId": {"commandNamespace": namespace, "commandName": name}},
        )
        return bool((res or {}).get("available"))

    # --- perintah bawaan yang dipakai ---------------------------------------------------
    def product_info(self) -> dict:
        return self.command("API.GetProductInfo")

    def count_elements(self, element_type: str) -> int:
        res = self.command("API.GetElementsByType", {"elementType": element_type})
        return len((res or {}).get("elements", []))
