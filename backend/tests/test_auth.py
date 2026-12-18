from app.core.config import settings
from tests.conftest import PASSWORD


async def test_register_and_duplicate(client):
    body = {"email": "a@example.com", "password": PASSWORD}
    assert (await client.post("/api/auth/register", json=body)).status_code == 201
    assert (await client.post("/api/auth/register", json=body)).status_code == 409


async def test_register_response_has_no_password(client):
    r = await client.post(
        "/api/auth/register", json={"email": "b@example.com", "password": PASSWORD}
    )
    assert "password" not in r.text.lower()


async def test_login_wrong_password_and_unknown_user_look_the_same(client, make_user):
    await make_user("c@example.com")
    r1 = await client.post(
        "/api/auth/login", data={"username": "c@example.com", "password": "mala"}
    )
    r2 = await client.post(
        "/api/auth/login", data={"username": "nadie@example.com", "password": "mala"}
    )
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json()


async def test_me_requires_valid_token(client, make_user):
    assert (await client.get("/api/auth/me")).status_code == 401
    bad = {"Authorization": "Bearer basura"}
    assert (await client.get("/api/auth/me", headers=bad)).status_code == 401
    good = await make_user("d@example.com")
    r = await client.get("/api/auth/me", headers=good)
    assert r.status_code == 200
    assert r.json()["email"] == "d@example.com"


async def test_login_rate_limit(client, make_user):
    await make_user("e@example.com")
    for _ in range(settings.LOGIN_MAX_PER_USER):
        r = await client.post(
            "/api/auth/login", data={"username": "e@example.com", "password": "mala"}
        )
        assert r.status_code == 401

    # blocked, even with the right password
    r = await client.post(
        "/api/auth/login", data={"username": "e@example.com", "password": PASSWORD}
    )
    assert r.status_code == 429
    assert "retry-after" in r.headers

    # another account from the same IP is not locked out
    r = await client.post(
        "/api/auth/login", data={"username": "otro@example.com", "password": "mala"}
    )
    assert r.status_code == 401