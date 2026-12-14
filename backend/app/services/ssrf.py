import asyncio
import ipaddress
import socket
from urllib.parse import urlsplit

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443, 8080, 8443}


class UnsafeURL(ValueError):
    pass


def _check_ip(raw_ip: str) -> None:
    addr = ipaddress.ip_address(raw_ip)
    if addr.version == 6 and addr.ipv4_mapped:  # ::ffff:127.0.0.1 trick
        addr = addr.ipv4_mapped
    # is_global is False for private, loopback, link-local, CGNAT, reserved...
    if not addr.is_global:
        raise UnsafeURL("URL resolves to a non-public address")


async def validate_public_url(url: str) -> str:
    parts = urlsplit(url)

    if parts.scheme not in ALLOWED_SCHEMES:
        raise UnsafeURL("Only http and https URLs are allowed")
    if not parts.hostname:
        raise UnsafeURL("URL has no host")
    if parts.username or parts.password:
        raise UnsafeURL("Credentials in the URL are not allowed")

    port = parts.port or (443 if parts.scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise UnsafeURL(f"Port {port} is not allowed")

    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise UnsafeURL("Host could not be resolved")

    for info in infos:  # every resolved IP must be public
        _check_ip(info[4][0])

    return url