"""Server HTTP palsu yang meniru JSON API ArchiCAD, untuk uji tanpa ArchiCAD.

Hanya meniru format kabel (lihat bridge/ac.py). Isi jawaban adalah data uji.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Callable


class FakeArchicad:
    def __init__(self, handlers: dict[str, Callable[[dict], dict]]):
        self.handlers = handlers
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append(body)
                fn = outer.handlers.get(body["command"])
                if fn is None:
                    res = {"succeeded": False, "error": {"code": 1, "message": f"unknown {body['command']}"}}
                else:
                    res = fn(body.get("parameters") or {})
                data = json.dumps(res).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def ok(result: dict) -> dict:
    return {"succeeded": True, "result": result}


def standard_handlers(addon: dict[str, Callable[[dict], dict]] | None = None, beams: int = 1, columns: int = 2):
    addon = addon or {}

    def execute(params):
        cid = params["addOnCommandId"]
        fn = addon.get(f"{cid['commandNamespace']}.{cid['commandName']}")
        if fn is None:
            return {"succeeded": False, "error": {"code": 4010, "message": "Add-On command not found"}}
        return ok({"addOnCommandResponse": fn(params.get("addOnCommandParameters") or {})})

    def available(params):
        cid = params["addOnCommandId"]
        return ok({"available": f"{cid['commandNamespace']}.{cid['commandName']}" in addon})

    def by_type(params):
        n = {"Beam": beams, "Column": columns}.get(params["elementType"], 0)
        return ok({"elements": [{"elementId": {"guid": f"00000000-0000-0000-0000-{i:012d}"}} for i in range(n)]})

    return {
        "API.IsAlive": lambda p: ok({"isAlive": True}),
        "API.GetProductInfo": lambda p: ok({"version": 29, "buildNumber": 3100, "languageCode": "INT"}),
        "API.GetElementsByType": by_type,
        "API.IsAddOnCommandAvailable": available,
        "API.ExecuteAddOnCommand": execute,
    }
