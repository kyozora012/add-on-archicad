"""Uji A0: jalur Python ke ArchiCAD.

- Uji dengan server palsu berjalan selalu (memeriksa format kabel dan penanganan galat).
- Uji `archicad` berjalan hanya bila ArchiCAD sungguhan terbuka; selain itu di-skip.
"""
import pytest

from bridge import ac as acmod
from bridge.ac import Archicad, ArchicadNotRunning, CommandFailed, MultipleInstances
from bridge.ping import collect, format_report, main
from tests.fake_archicad import FakeArchicad, standard_handlers

PING_RESPONSE = {
    "addOnName": "ArchiStrukturAnalisa",
    "addOnVersion": "0.1.0",
    "archicad": {"mainVersion": 29, "releaseVersion": 0, "buildNumber": 3100, "language": "INT"},
    "projectName": "Portal uji",
}


def test_ping_dengan_addon():
    with FakeArchicad(standard_handlers({"ArchiStruktur.Ping": lambda p: PING_RESPONSE})) as fake:
        d = collect(Archicad.connect(port=fake.port))
    assert d["beam_count"] == 1 and d["column_count"] == 2
    assert d["archicad_version"] == 29
    assert d["project_name"] == "Portal uji"
    assert d["addon_ping"]["addOnName"] == "ArchiStrukturAnalisa"
    rep = format_report(d)
    assert "Balok      : 1" in rep and "Kolom      : 2" in rep


def test_format_kabel_execute_addon_command():
    with FakeArchicad(standard_handlers({"ArchiStruktur.Ping": lambda p: PING_RESPONSE})) as fake:
        Archicad(fake.port).addon_command("Ping", {"a": 1})
        req = [r for r in fake.requests if r["command"] == "API.ExecuteAddOnCommand"][0]
    assert req["parameters"] == {
        "addOnCommandId": {"commandNamespace": "ArchiStruktur", "commandName": "Ping"},
        "addOnCommandParameters": {"a": 1},
    }


def test_ping_tanpa_addon():
    with FakeArchicad(standard_handlers({})) as fake:
        d = collect(Archicad.connect(port=fake.port))
    assert d["addon_ping"] is None
    assert "belum dimuat" in d["addon_error"]
    assert d["beam_count"] == 1


def test_galat_dari_addon_diteruskan():
    err = {"error": {"code": -2130313112, "message": "Gagal mengambil Analytical Model"}}
    with FakeArchicad(standard_handlers({"ArchiStruktur.GetAnalyticalModel": lambda p: err})) as fake:
        with pytest.raises(CommandFailed, match="Gagal mengambil Analytical Model"):
            Archicad(fake.port).addon_command("GetAnalyticalModel")


def test_archicad_tidak_berjalan(monkeypatch):
    monkeypatch.setattr(acmod, "probe", lambda port, timeout=0: False)
    with pytest.raises(ArchicadNotRunning, match="tidak ditemukan"):
        Archicad.connect()
    assert main([]) == 2


def test_lebih_dari_satu_instans(monkeypatch):
    monkeypatch.setattr(acmod, "probe", lambda port, timeout=0: port in (19723, 19725))
    with pytest.raises(MultipleInstances, match="2 instans"):
        Archicad.connect()


def test_port_tertentu_tidak_menjawab(monkeypatch):
    monkeypatch.setattr(acmod, "probe", lambda port, timeout=0: False)
    with pytest.raises(ArchicadNotRunning, match="port 19730"):
        Archicad.connect(port=19730)


def test_probe_port_mati():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    assert acmod.probe(port, timeout=0.5) is False


@pytest.mark.archicad
def test_archicad_sungguhan():
    ports = acmod.find_ports(timeout=0.5)
    if len(ports) != 1:
        pytest.skip("ArchiCAD tidak berjalan (atau lebih dari satu instans)")
    d = collect(Archicad(ports[0]))
    assert d["beam_count"] >= 0 and d["column_count"] >= 0
