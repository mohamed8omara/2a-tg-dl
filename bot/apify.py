"""Optional Threads fallback through an Apify actor.

Only used when the free embed trick fails and APIFY_TOKEN is set. The default
actor is easyapi/threads-post-media-downloader because it returns direct CDN
links and needs no residential proxy, which keeps a rescue cheap. Another actor
can be selected with APIFY_ACTOR in config.env.
"""

from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .config import Config
from .platforms import Platform, detect_platform

log = logging.getLogger(__name__)

DEFAULT_ACTOR = "easyapi/threads-post-media-downloader"
ENDPOINT = "https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items"
TIMEOUT = 240
VIDEO_EXTENSIONS = {"mp4", "mov", "m4v", "webm"}


class ApifyLimitReached(Exception):
    """The Apify account hit its free monthly usage limit."""


class ApifyCapReached(Exception):
    """The bot's own monthly call cap was reached before spending anything."""


class UsageTracker:
    """Counts Apify calls per calendar month so the bot caps itself."""

    def __init__(self, path: Path, limit: int):
        self.path = Path(path)
        self.limit = int(limit or 0)

    def _month(self) -> str:
        return time.strftime("%Y-%m")

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
        return {}

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, self.path)
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def count(self) -> int:
        data = self._read()
        if data.get("month") != self._month():
            return 0
        return int(data.get("count") or 0)

    def take(self) -> int:
        """Reserve one call for this month. Raises when the cap is reached."""
        used = self.count()
        if self.limit and used >= self.limit:
            raise ApifyCapReached(f"{used}/{self.limit}")
        used += 1
        self._write({"month": self._month(), "count": used})
        return used


@dataclass
class ApifyMedia:
    video_url: str
    video_count: int = 1
    image_count: int = 0
    title: str = ""


def fetch_threads_media(cfg: Config, url: str) -> ApifyMedia | None:
    """Return the first video of a Threads post, or None."""
    if not cfg.apify_token:
        return None
    # Hard limit: Apify is for Threads links only, nothing else, ever.
    if detect_platform(url) is not Platform.THREADS:
        log.info("Apify متخطّى: اللينك مش ثريدز")
        return None

    tracker = UsageTracker(cfg.apify_usage_file, cfg.apify_monthly_limit)
    tracker.take()

    name = cfg.apify_actor or DEFAULT_ACTOR
    actor = name.replace("/", "~")
    endpoint = ENDPOINT.format(actor=actor) + f"?token={cfg.apify_token}"

    # One run per attempt at most: the second shape is only tried when the
    # first request did not even go through, so a failed post cannot burn
    # two runs.
    for payload in _payloads(name, url):
        items = _post(endpoint, payload)
        if items is None:
            continue
        for item in items:
            media = _media_from_item(item)
            if media is not None:
                log.info(
                    "Apify رجّع فيديو لثريدز (فيديوهات: %d، صور: %d)",
                    media.video_count,
                    media.image_count,
                )
                return media
        return None
    return None


def _payloads(actor_name: str, url: str) -> list[dict]:
    lowered = actor_name.lower()
    if "epctex" in lowered:
        return [
            {
                "startUrls": [url],
                "proxy": {"useApifyProxy": True, "apifyProxyGroups": ["RESIDENTIAL"]},
            }
        ]
    if "easyapi" in lowered or "media-downloader" in lowered:
        return [{"links": [url]}]
    return [{"startUrls": [url]}, {"links": [url]}]


def _media_from_item(item: dict) -> ApifyMedia | None:
    result = item.get("result") if isinstance(item.get("result"), dict) else {}
    title = str(result.get("title") or item.get("title") or "").strip()

    medias = result.get("medias") or item.get("medias") or []
    if isinstance(medias, list) and medias:
        videos = [m for m in medias if _is_video(m)]
        if videos:
            return ApifyMedia(
                video_url=videos[0]["url"],
                video_count=len(videos),
                image_count=len(medias) - len(videos),
                title=title,
            )

    urls = item.get("downloadUrls") or result.get("downloadUrls") or []
    if isinstance(urls, list) and urls:
        return ApifyMedia(video_url=urls[0], video_count=len(urls), title=title)

    for key in ("downloadUrl", "videoUrl"):
        link = item.get(key) or result.get(key)
        if isinstance(link, str) and link.startswith("http"):
            return ApifyMedia(video_url=link, title=title)

    # A plain "url" field is usually the post link, so only take it when it
    # points at a media file.
    for key in ("url",):
        link = item.get(key) or result.get(key)
        if isinstance(link, str) and _looks_like_video(link):
            return ApifyMedia(video_url=link, title=title)
    return None


def _is_limit_error(text: str) -> bool:
    lowered = (text or "").lower()
    return any(
        word in lowered
        for word in ("usage", "credit", "limit", "quota", "insufficient", "payment")
    )


def _looks_like_video(link: str) -> bool:
    path = link.split("?")[0].lower()
    return any(path.endswith("." + ext) for ext in VIDEO_EXTENSIONS)


def _is_video(media: dict) -> bool:
    if not isinstance(media, dict):
        return False
    kind = str(media.get("type") or "").lower()
    extension = str(media.get("extension") or "").lower()
    link = str(media.get("url") or "")
    if kind == "video" or extension in VIDEO_EXTENSIONS:
        return bool(link)
    return link.split("?")[0].lower().endswith(tuple("." + ext for ext in VIDEO_EXTENSIONS))


def _post(endpoint: str, payload: dict) -> list[dict] | None:
    """Run the actor once. None means "that payload did not work, try another"."""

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
        if exc.code in (401, 402, 403) and _is_limit_error(detail):
            raise ApifyLimitReached(detail) from exc
        if exc.code == 402:
            raise ApifyLimitReached(detail) from exc
        return None
    except Exception:  # noqa: BLE001 - the fallback must never break the bot
        log.warning("Apify request failed", exc_info=True)
        return None

    if isinstance(body, list):
        return [item for item in body if isinstance(item, dict)]
    if isinstance(body, dict) and body.get("error"):
        message = str(body.get("error"))
        if _is_limit_error(message):
            raise ApifyLimitReached(message)
        log.warning("Apify error: %s", message[:200])
        return None
    if isinstance(body, dict):
        items = body.get("data") or body.get("items") or []
        return [item for item in items if isinstance(item, dict)]
    return None
