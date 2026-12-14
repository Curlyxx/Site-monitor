import asyncio
import ipaddress
import socket

import httpx

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443, 8080, 8443}


class UnsafeURL(ValueError):
    pass


def _check_ip(raw_ip: str) -> None:
    addr = ipaddress.ip_address(raw_ip)
    if addr.version == 6 and addr.ipv4_mapped:  # ::ffff:127.0.0.1 trick
        addr = addr.ipv4_mapped
    if not addr.is_global or addr.is_multicast:
        raise UnsafeURL("URL resolves to a non-public address")


async def resolve_public(url: str) -> tuple[httpx.URL, list[str]]:
    """Validate the URL and return it with the IPs that passed the check."""
    try:
        parsed = httpx.URL(url)
    except httpx.InvalidURL:
        raise UnsafeURL("Invalid URL")

    if parsed.scheme not in ALLOWED_SCHEMES:
        raise UnsafeURL("Only http and https URLs are allowed")
    if not parsed.host:
        raise UnsafeURL("URL has no host")
    if parsed.userinfo:
        raise UnsafeURL("Credentials in the URL are not allowed")

    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise UnsafeURL(f"Port {port} is not allowed")

    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(
            parsed.raw_host.decode(), port, type=socket.SOCK_STREAM
        )
    except (socket.gaierror, UnicodeError):
        raise UnsafeURL("Host could not be resolved")

    ips = list(dict.fromkeys(info[4][0] for info in infos))
    for ip in ips:  # every resolved IP must be public
        _check_ip(ip)
    return parsed, ips


async def validate_public_url(url: str) -> str:
    await resolve_public(url)
    return url