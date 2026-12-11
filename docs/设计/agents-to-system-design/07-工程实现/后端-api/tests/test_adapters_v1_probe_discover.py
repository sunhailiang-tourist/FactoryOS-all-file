"""V1 adapters：web_probe / map_discover 单元覆盖。"""

from __future__ import annotations

from adapters.map_discover import discover_candidate_tree
from adapters.web_probe import probe_web


def test_web_probe_empty_and_scheme():
    assert probe_web(url="", username="", password="")["reachable"] is False
    assert probe_web(url="ftp://x", username="a", password="b")["error"] == "url_scheme"


def test_web_probe_reachable_monkey(monkeypatch):
    class _Resp:
        status = 200

        def read(self, _n):
            return b"ok"

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(
        "adapters.web_probe.urllib.request.urlopen",
        lambda *a, **k: _Resp(),
    )
    r = probe_web(url="https://example.com", username="u", password="p")
    assert r["reachable"] is True
    assert r["credentials_present"] is True


def test_map_discover_fixture_has_closed_loop_and_suspect():
    nodes = discover_candidate_tree(system_label="DemoERP", mode="fixture")
    assert any(n["kind"] == "system" and n["name"] == "DemoERP" for n in nodes)
    assert any(n.get("closed_loop") for n in nodes)
    assert any(n.get("status") == "suspect" for n in nodes)
    assert all(not str(n.get("source_hint", "")).startswith("sql:") for n in nodes)
