import pytest

from app.services.ssrf import UnsafeURL, validate_public_url

BLOCKED = [
    "http://127.0.0.1/",
    "http://localhost/",
    "http://0.0.0.0/",
    "http://10.0.0.1/",
    "http://172.16.0.1/",
    "http://192.168.1.1/",
    "http://169.254.169.254/latest/meta-data/",  # cloud metadata
    "http://[::1]/",
    "http://[::ffff:127.0.0.1]/",  # IPv4-mapped IPv6
    "http://2130706433/",  # 127.0.0.1 as a decimal number
    "http://0x7f000001/",  # 127.0.0.1 as hex
    "ftp://example.com/",
    "file:///etc/passwd",
]


@pytest.mark.parametrize("url", BLOCKED)
async def test_blocks_unsafe_urls(url):
    with pytest.raises(UnsafeURL):
        await validate_public_url(url)


async def test_allows_public_ip():
    assert await validate_public_url("http://8.8.8.8/")


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://169.254.169.254/"])
async def test_api_rejects_unsafe_monitor_url(client, make_user, url):
    headers = await make_user("ssrf@example.com")
    r = await client.post(
        "/api/monitors",
        json={"name": "x", "url": url, "interval_seconds": 60},
        headers=headers,
    )
    assert r.status_code == 422


async def test_api_rejects_unsafe_url_on_update(client, make_user):
    headers = await make_user("ssrf2@example.com")
    r = await client.post(
        "/api/monitors",
        json={"name": "x", "url": "http://8.8.8.8/", "interval_seconds": 60},
        headers=headers,
    )
    mid = r.json()["id"]
    r = await client.patch(
        f"/api/monitors/{mid}", json={"url": "http://127.0.0.1/"}, headers=headers
    )
    assert r.status_code == 422