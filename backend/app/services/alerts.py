import logging

import httpx

from app.core.config import settings

logger = logging.getLogger("arq.alerts")


async def send_alert(name: str, url: str, ok: bool, detail: str) -> None:
    if not settings.DISCORD_WEBHOOK_URL:
        logger.warning("Alert skipped: DISCORD_WEBHOOK_URL is empty")
        return
    status = "🟢 Recovered" if ok else "🔴 Down"
    payload = {
        "content": f"{status}: {name}\n<{url}>\n{detail}",
        "allowed_mentions": {"parse": []},  # a monitor name can't ping @everyone
    }
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(settings.DISCORD_WEBHOOK_URL, json=payload)
            response.raise_for_status()
        logger.info("Discord alert sent: %s (HTTP %s)", name, response.status_code)
    except httpx.HTTPStatusError as e:
        logger.warning("Alert failed: HTTP %s", e.response.status_code)
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        # log only the type: the message would include the secret URL
        logger.warning("Alert failed: %s", type(e).__name__)