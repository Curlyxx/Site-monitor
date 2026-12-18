import pytest

from app.core.config import settings

NEW = {"name": "mine", "url": "http://8.8.8.8/", "interval_seconds": 60}


async def test_other_user_gets_404_everywhere(client, make_user):
    a = await make_user("a@example.com")
    b = await make_user("b@example.com")
    r = await client.post("/api/monitors", json=NEW, headers=a)
    assert r.status_code == 201
    mid = r.json()["id"]

    attempts = [
        ("GET", f"/api/monitors/{mid}", None),
        ("PATCH", f"/api/monitors/{mid}", {"name": "hacked"}),
        ("DELETE", f"/api/monitors/{mid}", None),
        ("GET", f"/api/monitors/{mid}/results", None),
        ("GET", f"/api/monitors/{mid}/stats", None),
    ]
    for method, path, body in attempts:
        r = await client.request(method, path, json=body, headers=b)
        assert r.status_code == 404, f"{method} {path} -> {r.status_code}"

    # B's list is empty, and A's monitor is intact
    assert (await client.get("/api/monitors", headers=b)).json() == []
    r = await client.get(f"/api/monitors/{mid}", headers=a)
    assert r.status_code == 200
    assert r.json()["name"] == "mine"


@pytest.mark.parametrize(
    "method,path",
    [("GET", "/api/monitors"), ("POST", "/api/monitors"), ("GET", "/api/monitors/1")],
)
async def test_requires_auth(client, method, path):
    r = await client.request(method, path, json=NEW if method == "POST" else None)
    assert r.status_code == 401


async def test_monitor_limit(client, make_user, monkeypatch):
    monkeypatch.setattr(settings, "MAX_MONITORS_PER_USER", 2)
    h = await make_user("limit@example.com")
    for _ in range(2):
        assert (await client.post("/api/monitors", json=NEW, headers=h)).status_code == 201
    assert (await client.post("/api/monitors", json=NEW, headers=h)).status_code == 403

    # the limit is per user
    other = await make_user("other@example.com")
    assert (await client.post("/api/monitors", json=NEW, headers=other)).status_code == 201