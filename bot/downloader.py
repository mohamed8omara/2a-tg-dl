"""yt-dlp wrapper: probe a link, download it, map errors to Arabic messages."""

from __future__ import annotations

import logging
import shutil
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import yt_dlp

from . import i18n
from .config import Config
from .formats import (
    QUALITY_LADDER,
    audio_format,
    best_audio_stream,
    best_stream,
    estimate_audio_bytes,
    estimate_sizes,
    video_format,
)

log = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int | None, float | None], None]
CancelCheck = Callable[[], bool]


class DownloadError(Exception):
    """A download problem already translated into something the user can read."""

    def __init__(self, message: str, *, cookies: bool = False):
        super().__init__(message)
        self.message = message
        self.cookies = cookies


@dataclass
class MediaInfo:
    url: str
    title: str
    duration: int | None = None
    uploader: str = ""
    thumbnail: str | None = None
    extractor: str = ""
    estimates: dict[int, int] = field(default_factory=dict)
    audio_bytes: int | None = None


@dataclass
class DownloadedFile:
    path: Path
    title: str
    duration: int | None = None
    uploader: str = ""
    size: int = 0

    @property
    def is_audio(self) -> bool:
        return self.path.suffix.lower() in {".mp3", ".m4a", ".opus", ".ogg", ".wav"}


def resolve_ffmpeg(cfg: Config) -> str | None:
    """Find ffmpeg: explicit config, then PATH, then the bundled imageio build."""
    if cfg.ffmpeg_path:
        candidate = Path(cfg.ffmpeg_path).expanduser()
        if candidate.is_file():
            return str(candidate)
        log.warning("FFMPEG_PATH مش موجود: %s", cfg.ffmpeg_path)
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # pragma: no cover - optional dependency
        log.warning("مفيش ffmpeg متاح، هينزل فيديو مدمج بس")
        return None


def _base_opts(cfg: Config, out_dir: Path, ffmpeg: str | None) -> dict:
    opts: dict = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "noplaylist": True,
        "paths": {"home": str(out_dir)},
        "outtmpl": {"default": "%(title).120B [%(id)s].%(ext)s"},
        "windowsfilenames": True,
        "restrictfilenames": False,
        "retries": 5,
        "fragment_retries": 5,
        "socket_timeout": 30,
        "concurrent_fragment_downloads": 4,
        "overwrites": True,
        "nopart": False,
        "cachedir": False,
        "trim_file_name": 160,
    }
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    if cfg.cookies_file:
        opts["cookiefile"] = str(cfg.cookies_file)
    return opts


def probe(cfg: Config, url: str) -> MediaInfo:
    """Fetch metadata without downloading, so we can show title and sizes."""
    ffmpeg = resolve_ffmpeg(cfg)
    opts = _base_opts(cfg, Path("."), ffmpeg)
    opts["skip_download"] = True
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise _translate(exc) from exc
    except Exception as exc:  # noqa: BLE001 - yt-dlp raises plenty of types
        raise DownloadError(i18n.ERROR_GENERIC.format(reason=str(exc)[:300])) from exc

    if not info:
        raise DownloadError(i18n.NOT_A_MEDIA)
    if info.get("_type") == "playlist":
        entries = [entry for entry in (info.get("entries") or []) if entry]
        if not entries:
            raise DownloadError(i18n.NOT_A_MEDIA)
        info = entries[0]

    estimates = estimate_sizes(info)
    audio_bytes = estimate_audio_bytes(info)
    if info.get("formats") and (
        len(estimates) < len(QUALITY_LADDER) or audio_bytes is None
    ):
        audio_bytes = _fill_missing_sizes(info, estimates, audio_bytes)

    return MediaInfo(
        url=url,
        title=(info.get("title") or "فيديو").strip(),
        duration=info.get("duration"),
        uploader=(info.get("uploader") or info.get("channel") or "").strip(),
        thumbnail=info.get("thumbnail"),
        extractor=info.get("extractor_key") or "",
        estimates=estimates,
        audio_bytes=audio_bytes,
    )


def download(
    cfg: Config,
    url: str,
    out_dir: Path,
    *,
    height: int | None = None,
    audio: bool = False,
    on_progress: ProgressCallback | None = None,
    should_cancel: CancelCheck | None = None,
) -> DownloadedFile:
    """Download one media file into out_dir and return what landed on disk."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = resolve_ffmpeg(cfg)
    opts = _base_opts(cfg, out_dir, ffmpeg)

    if audio:
        if not ffmpeg:
            raise DownloadError("تحويل الصوت محتاج ffmpeg، ومش موجود على الجهاز.")
        opts["format"] = audio_format()
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            },
            {"key": "FFmpegMetadata"},
        ]
    else:
        opts["format"] = video_format(height or 1080, need_ffmpeg=bool(ffmpeg))
        if ffmpeg:
            opts["merge_output_format"] = "mp4"

    def hook(status: dict) -> None:
        if should_cancel is not None and should_cancel():
            raise yt_dlp.utils.DownloadCancelled("canceled by user")
        if on_progress is None or status.get("status") != "downloading":
            return
        total = status.get("total_bytes") or status.get("total_bytes_estimate")
        on_progress(
            int(status.get("downloaded_bytes") or 0),
            int(total) if total else None,
            status.get("speed"),
        )

    opts["progress_hooks"] = [hook]

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadCancelled as exc:
        raise DownloadError("اتلغى.") from exc
    except yt_dlp.utils.DownloadError as exc:
        raise _translate(exc) from exc
    except Exception as exc:  # noqa: BLE001
        raise DownloadError(i18n.ERROR_GENERIC.format(reason=str(exc)[:300])) from exc

    if info and info.get("_type") == "playlist":
        entries = [entry for entry in (info.get("entries") or []) if entry]
        info = entries[0] if entries else info

    media_path = _pick_file(out_dir)
    if media_path is None:
        raise DownloadError(i18n.ERROR_GENERIC.format(reason="الملف مش موجود بعد التنزيل"))

    return DownloadedFile(
        path=media_path,
        title=((info or {}).get("title") or media_path.stem).strip(),
        duration=(info or {}).get("duration"),
        uploader=((info or {}).get("uploader") or "").strip(),
        size=media_path.stat().st_size,
    )


def _head_size(fmt: dict | None, timeout: float = 6.0) -> int | None:
    """Ask the CDN for the exact byte size with a HEAD request."""
    if not fmt:
        return None
    url = fmt.get("url") or ""
    if not url.startswith("http"):
        return None
    headers = dict(fmt.get("http_headers") or {})
    headers.setdefault("User-Agent", "Mozilla/5.0")
    try:
        request = urllib.request.Request(url, method="HEAD", headers=headers)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            length = response.headers.get("Content-Length")
            if length and str(length).isdigit():
                return int(length)
    except Exception:  # noqa: BLE001 - a missing size is not an error
        log.debug("HEAD size failed", exc_info=True)
    return None


def _fill_missing_sizes(
    info: dict, estimates: dict[int, int], audio_bytes: int | None
) -> int | None:
    """Fill the gaps from the CDN when the site reported no sizes at all."""
    audio_stream = best_audio_stream(info)
    if audio_bytes is None and audio_stream is not None:
        audio_bytes = _head_size(audio_stream)
    for height in QUALITY_LADDER:
        if height in estimates:
            continue
        size = _head_size(best_stream(info, height))
        if size:
            estimates[height] = size + (audio_bytes or 0)
    return audio_bytes


def _pick_file(out_dir: Path) -> Path | None:
    candidates = [
        item
        for item in out_dir.iterdir()
        if item.is_file() and item.suffix.lower() not in {".part", ".ytdl", ".json", ".txt"}
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda item: item.stat().st_size)


def _translate(exc: Exception) -> DownloadError:
    """Turn a yt-dlp error into a short Arabic message."""
    raw = str(exc)
    lowered = raw.lower()
    log.info("yt-dlp error: %s", raw.splitlines()[0][:300] if raw else "")

    if "unable to obtain file audio codec" in lowered or "no audio" in lowered:
        return DownloadError(i18n.ERROR_NO_AUDIO)
    if "empty media response" in lowered or "empty response" in lowered:
        return DownloadError(i18n.ERROR_EMPTY_MEDIA)
    if "unexpected response from webpage request" in lowered:
        return DownloadError(i18n.ERROR_SITE_BLOCKED)
    if "sign in to confirm" in lowered or "cookies" in lowered or "bot check" in lowered:
        return DownloadError(i18n.ERROR_COOKIES, cookies=True)
    if "private" in lowered or "login required" in lowered or "requires authentication" in lowered:
        return DownloadError(i18n.ERROR_PRIVATE)
    if "not available in your country" in lowered or "geo" in lowered and "block" in lowered:
        return DownloadError(i18n.ERROR_GEO)
    if "live stream" in lowered or "is_live" in lowered:
        return DownloadError(i18n.ERROR_LIVE)
    if "requested format is not available" in lowered:
        return DownloadError(i18n.ERROR_FORMAT)
    if "unsupported url" in lowered:
        return DownloadError(i18n.ERROR_UNSUPPORTED)
    if "video unavailable" in lowered or "not found" in lowered or "404" in lowered:
        return DownloadError(i18n.ERROR_UNAVAILABLE)

    first_line = raw.splitlines()[0] if raw else "سبب غير معروف"
    cleaned = first_line.replace("ERROR: ", "").strip()
    return DownloadError(i18n.ERROR_GENERIC.format(reason=cleaned[:300]))
