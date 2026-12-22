"""Optional Threads fallback through an Apify actor.

Only used when the free embed trick fails and APIFY_TOKEN is set. Apify bills
per result plus proxy traffic, so this stays a rescue path, not the default.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request

from .config import Config

log = logging.getLogger(__name__)

ACTOR = "epctex~threads-video-downloader"
ENDPOINT = f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items"
TIMEOUT = 240


def fetch_threads_video(cfg: Config, url: str) -> str | None:
    """Return a direct file URL for a Threads post, or None."""
    if not cfg.apify_token:
        return None

    endpoint = f"{ENDPOINT}?token={cfg.apify_token}"
    payloads = [
        {"startUrls": [url], "proxy": {"useApifyProxy": True, "apifyProxyGroups": ["RESIDENTIAL"]}},
        {
            "startUrls": [{"url": url}],
            "proxy": {"useApifyProxy": True, "apifyProxyGroups": ["RESIDENTIAL"]},
        },
    ]
    for payload in payloads:
        items = _post(endpoint, payload)
        if not items:
            continue
        for item in items:
            link = item.get("downloadUrl") or item.get("videoUrl") or item.get("url")
            if link:
                log.info("Apify رجّع لينك لثريدز: %s", link[:80])
                return link
    return None


def _post(endpoint: str, payload: dict) -> list[dict] | None:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:200]
        log.warning("Apify HTTP %s: %s", exc.code, detail)
        return None
    except Exception:  # noqa: BLE001 - the fallback must never break the bot
        log.warning("Apify request failed", exc_info=True)
        return None

    if isinstance(body, list):
        return [item for item in body if isinstance(item, dict)]
    if isinstance(body, dict):
        items = body.get("data") or body.get("items") or []
        return [item for item in items if isinstance(item, dict)]
    return None
