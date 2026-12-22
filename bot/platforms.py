"""URL detection and cleanup for the supported sites."""

from __future__ import annotations

import re
from enum import Enum
from urllib.parse import parse_qs, urlparse


class Platform(str, Enum):
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    THREADS = "threads"
    OTHER = "other"


# Sites the downloader engine can actually handle today.
SUPPORTED = (Platform.YOUTUBE, Platform.TIKTOK, Platform.INSTAGRAM, Platform.FACEBOOK)

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}
TIKTOK_HOSTS = {"tiktok.com", "www.tiktok.com", "m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}
INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com", "instagr.am"}
FACEBOOK_HOSTS = {
    "facebook.com",
    "www.facebook.com",
    "m.facebook.com",
    "web.facebook.com",
    "fb.watch",
    "fb.com",
}
THREADS_HOSTS = {"threads.net", "www.threads.net", "threads.com", "www.threads.com"}

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
THREADS_POST_RE = re.compile(r"/post/([A-Za-z0-9_-]+)")

# Query params that only carry tracking and should be stripped before download.
TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "igshid",
    "igsh",
    "si",
    "ref",
    "ref_src",
    "ref_url",
    "feature",
    "is_from_webapp",
    "sender_device",
    "web_id",
    "_r",
    "_t",
}


def _host(url: str) -> str:
    try:
        return (urlparse(url).netloc or "").lower().split(":")[0]
    except ValueError:
        return ""


def detect_platform(url: str) -> Platform:
    host = _host(url)
    if not host:
        return Platform.OTHER
    if host in YOUTUBE_HOSTS:
        return Platform.YOUTUBE
    if host in TIKTOK_HOSTS:
        return Platform.TIKTOK
    if host in INSTAGRAM_HOSTS:
        return Platform.INSTAGRAM
    if host in FACEBOOK_HOSTS:
        return Platform.FACEBOOK
    if host in THREADS_HOSTS:
        return Platform.THREADS
    return Platform.OTHER


def extract_urls(text: str, limit: int = 10) -> list[str]:
    """Pull unique http(s) links out of a message, cleaned and de-duplicated."""
    found: list[str] = []
    seen: set[str] = set()
    for raw in URL_RE.findall(text or ""):
        url = clean_url(raw)
        if not url:
            continue
        key = url.lower().rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        found.append(url)
        if len(found) >= limit:
            break
    return found


def clean_url(url: str) -> str:
    """Drop tracking params and trailing punctuation, keep what the site needs."""
    url = url.strip().rstrip(".,;:!?)]}\u200f\u200e>")
    try:
        parsed = urlparse(url)
    except ValueError:
        return ""
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""

    platform = detect_platform(url)
    query = parse_qs(parsed.query, keep_blank_values=False)

    if platform is Platform.YOUTUBE:
        video_id = youtube_video_id(url)
        if video_id:
            return f"https://www.youtube.com/watch?v={video_id}"
        keep = {k: v for k, v in query.items() if k in {"list", "index"}}
        rebuilt = _rebuild(parsed, keep)
        return rebuilt

    keep = {k: v for k, v in query.items() if k.lower() not in TRACKING_PARAMS}
    return _rebuild(parsed, keep)


def _rebuild(parsed, keep: dict[str, list[str]]) -> str:
    from urllib.parse import urlencode, urlunparse

    query = urlencode({k: v[0] for k, v in keep.items() if v})
    return urlunparse(
        (parsed.scheme, parsed.netloc, parsed.path, "", query, "")
    )


def youtube_video_id(url: str) -> str | None:
    host = _host(url)
    parsed = urlparse(url)
    if host in {"youtu.be", "www.youtu.be"}:
        candidate = parsed.path.lstrip("/").split("/")[0]
        return candidate if YOUTUBE_ID_RE.match(candidate) else None
    if parsed.path in {"/watch", "/watch/"}:
        candidate = parse_qs(parsed.query).get("v", [""])[0]
        return candidate if YOUTUBE_ID_RE.match(candidate) else None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
        candidate = parts[1]
        return candidate if YOUTUBE_ID_RE.match(candidate) else None
    return None


def threads_post_id(url: str) -> str | None:
    """The post id from a Threads link, used to build its embed URL."""
    try:
        path = urlparse(url).path or ""
    except ValueError:
        return None
    match = THREADS_POST_RE.search(path)
    return match.group(1) if match else None


def platform_label(platform: Platform) -> str:
    return {
        Platform.YOUTUBE: "يوتيوب",
        Platform.TIKTOK: "تيك توك",
        Platform.INSTAGRAM: "انستجرام",
        Platform.FACEBOOK: "فيسبوك",
        Platform.THREADS: "ثريدز",
        Platform.OTHER: "موقع غير معروف",
    }[platform]
