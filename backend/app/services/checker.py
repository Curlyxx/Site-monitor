import asyncio
import time
from datetime import datetime, timezone

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CheckResult, Monitor
from app.services.ssrf import UnsafeURL, resolve_public

from app.services.alerts import send_alert

MAX_REDIRECTS = 5
MAX_BYTES = 1_000_000
TOTAL_TIMEOUT = 20  # seconds, whole check including redirects
TIMEOUT = httpx.Timeout(10, connect=5)


async def _get(client: httpx.AsyncClient, url: str) -> tuple[int, str | None]:
    """One hop. Connects to an already validated IP. Returns (status, location)."""
    parsed, ips = await resolve_public(url)
    headers = {
        "Host": parsed.netloc.decode(),
        "Accept-Encoding": "identity",
        "User-Agent": "site-monitor",
    }
    extensions = {"sni_hostname": parsed.raw_host.decode()}  # TLS still checks the name

    for i, ip in enumerate(ips):
        try:
            async with client.stream(
                "GET", parsed.copy_with(host=ip), headers=headers, extensions=extensions
            ) as response:
                size = 0
                async for chunk in response.aiter_raw():
                    size += len(chunk)
                    if size >= MAX_BYTES:  # enough, stop downloading
                        break
                location = response.headers.get("location") if response.is_redirect else None
                return response.status_code, location
        except (httpx.ConnectError, httpx.ConnectTimeout):
            if i == len(ips) - 1:
                raise
    raise UnsafeURL("Host could not be resolved")


async def fetch(url: str) -> int:
    limits = httpx.Limits(max_keepalive_connections=0)  # never reuse across hosts
    async with httpx.AsyncClient(
        timeout=TIMEOUT, limits=limits, follow_redirects=False, trust_env=False
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            status, location = await _get(client, url)
            if location is None:
                return status
            url = str(httpx.URL(url).join(location))  # validated on the next loop
    raise UnsafeURL("Too many redirects")


async def check_monitor_url(db: AsyncSession, monitor: Monitor) -> CheckResult:
    status_code = None
    error = None
    start = time.perf_counter()
    try:
        async with asyncio.timeout(TOTAL_TIMEOUT):
            status_code = await fetch(monitor.url)
    except TimeoutError:
        error = "Timed out"
    except (httpx.HTTPError, httpx.InvalidURL, ValueError) as e:
        error = (str(e) or type(e).__name__)[:255]

    latency_ms = int((time.perf_counter() - start) * 1000)
    ok = status_code is not None and status_code < 400
    now = datetime.now(timezone.utc)

    result = CheckResult(
        monitor_id=monitor.id,
        ok=ok,
        status_code=status_code,
        latency_ms=latency_ms if status_code is not None else None,
        error=error,
        checked_at=now,
    )
    db.add(result)
    previous, name, url = monitor.is_up, monitor.name, monitor.url
    monitor.is_up = ok
    monitor.last_checked_at = now
    await db.commit()

    print(f"[MONITOR] {name} | previous={previous} | current={ok} | HTTP={status_code}", flush=True)

    # alert on a change, or if the very first check already fails
    if previous != ok and not (previous is None and ok):
        detail = error or f"HTTP {status_code}"
        await send_alert(name, url, ok, detail)
    return result