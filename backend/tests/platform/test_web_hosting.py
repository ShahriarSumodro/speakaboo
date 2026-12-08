"""The server can host the exported website (single-page app) next to the API."""

import importlib

from fastapi.testclient import TestClient


def test_site_is_served_with_deep_link_fallback_and_api_still_wins(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html><body>Speakaboo web</body></html>", encoding="utf-8")
    (tmp_path / "favicon.ico").write_bytes(b"icon")
    monkeypatch.setenv("WEB_DIST_DIR", str(tmp_path))
    import backend.main as main

    main = importlib.reload(main)
    try:
        with TestClient(main.app) as c:
            assert "Speakaboo web" in c.get("/").text
            assert "Speakaboo web" in c.get("/journey").text  # deep link after a refresh
            assert c.get("/favicon.ico").content == b"icon"
            assert c.get("/api/health").json()["status"] in ("ok", "degraded")  # the API is not swallowed
            assert c.get("/api/nope").status_code == 404
    finally:
        monkeypatch.delenv("WEB_DIST_DIR")
        importlib.reload(main)
