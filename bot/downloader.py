"""yt-dlp wrapper: probe a link, download it, map errors to Arabic messages."""

from __future__ import annotations

import logging
import re
import shutil
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import yt_dlp

from . import apify, i18n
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
from .platforms import Platform, detect_platform, threads_post_id

log = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int | None, float | None], None]
CancelCheck = Callable[[], bool]

SUBTITLE_EXTS = {".srt", ".vtt", ".ass", ".srv3", ".ttml"}
LANG_NAMES = {
    "ar": "عربي",
    "en": "إنجليزي",
    "fr": "فرنسي",
    "es": "إسباني",
    "de": "ألماني",
    "tr": "تركي",
    "it": "إيطالي",
    "ru": "روسي",
    "pt": "برتغالي",
    "hi": "هندي",
    "ur": "أردي",
    "fa": "فارسي",
    "id": "إندونيسي",
    "ms": "ماليزي",
    "ja": "ياباني",
    "ko": "كوري",
    "zh": "صيني",
    "nl": "هولندي",
    "pl": "بولندي",
    "sv": "سويدي",
    "he": "عبري",
    "el": "يوناني",
    "uk": "أوكراني",
    "ro": "روماني",
    "az": "أذري",
}
LANG_PRIORITY = ["ar", "en"]


class DownloadError(Exception):
    """A download problem already translated into something the user can read."""

    def __init__(self, message: str, *, cookies: bool = False):
        super().__init__(message)
        self.message = message
        self.cookies = cookies


@dataclass(frozen=True)
class Subtitle:
    code: str
    name: str
    auto: bool


@dataclass(frozen=True)
class AudioTrack:
    code: str
    name: str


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
    subtitles: list[Subtitle] = field(default_factory=list)
    audio_tracks: list[AudioTrack] = field(default_factory=list)
    single_format: bool = False
    resolved_url: str | None = None
    extra_videos: int = 0


@dataclass
class DownloadedFile:
    path: Path
    title: str
    duration: int | None = None
    uploader: str = ""
    size: int = 0
    extras: list[Path] = field(default_factory=list)

    @property
    def is_audio(self) -> bool:
        return self.path.suffix.lower() in {".mp3", ".m4a", ".opus", ".ogg", ".wav"}


def lang_name(code: str) -> str:
    base = (code or "").split("-")[0].split("_")[0].lower()
    return LANG_NAMES.get(base, code or "؟")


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


def _is_threads(url: str) -> bool:
    return detect_platform(url) is Platform.THREADS


def _target_url(url: str) -> tuple[str, dict]:
    """Threads has no extractor, but its embed page exposes the video tag."""
    if _is_threads(url):
        post_id = threads_post_id(url)
        if post_id:
            return (
                f"https://www.threads.net/@_/post/{post_id}/embed",
                {"force_generic_extractor": True},
            )
    return url, {}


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
        "continuedl": True,
        "cachedir": False,
        "trim_file_name": 160,
    }
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    if cfg.cookies_file:
        opts["cookiefile"] = str(cfg.cookies_file)
    return opts


def _subtitle_options(info: dict) -> list[Subtitle]:
    manual = {
        code: entries
        for code, entries in (info.get("subtitles") or {}).items()
        if entries and code != "live_chat"
    }
    auto = {
        code: entries
        for code, entries in (info.get("automatic_captions") or {}).items()
        if entries and code != "live_chat"
    }

    found: list[Subtitle] = []
    for code in manual:
        found.append(Subtitle(code=code, name=lang_name(code), auto=False))
    for code in auto:
        if code not in manual:
            found.append(Subtitle(code=code, name=lang_name(code), auto=True))

    def order(item: Subtitle) -> tuple[int, int, str]:
        base = item.code.split("-")[0]
        priority = LANG_PRIORITY.index(base) if base in LANG_PRIORITY else len(LANG_PRIORITY)
        return (priority, 1 if item.auto else 0, item.code)

    found.sort(key=order)
    return found[:8]


def _audio_tracks(info: dict) -> list[AudioTrack]:
    best: dict[str, float] = {}
    for fmt in info.get("formats") or []:
        if fmt.get("vcodec") not in (None, "none"):
            continue
        language = fmt.get("language")
        if not language:
            continue
        bitrate = fmt.get("abr") or fmt.get("tbr") or 0
        best[language] = max(best.get(language, 0), float(bitrate))
    if len(best) < 2:
        return []
    return [
        AudioTrack(code=code, name=lang_name(code))
        for code in sorted(best, key=lambda c: -best[c])
    ]


def probe(cfg: Config, url: str) -> MediaInfo:
    """Fetch metadata without downloading, so we can show title and options."""
    ffmpeg = resolve_ffmpeg(cfg)
    target, extra = _target_url(url)
    opts = _base_opts(cfg, Path("."), ffmpeg)
    opts.update(extra)
    opts["skip_download"] = True
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(target, download=False)
    except yt_dlp.utils.DownloadError as exc:
        fallback = _apify_fallback(cfg, url) if _is_threads(url) else None
        if fallback is not None:
            return fallback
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

    title = (info.get("title") or "فيديو").strip()
    single = False
    if _is_threads(url):
        post_id = threads_post_id(url) or ""
        title = f"ثريدز {post_id}".strip()
        single = True
    elif info.get("extractor_key") in {"Generic", "HTML5MediaEmbed"}:
        single = True

    estimates = estimate_sizes(info)
    audio_bytes = estimate_audio_bytes(info)
    if info.get("formats") and (
        len(estimates) < len(QUALITY_LADDER) or audio_bytes is None
    ):
        audio_bytes = _fill_missing_sizes(info, estimates, audio_bytes)
    if single and not estimates and info.get("formats"):
        size = _head_size((info.get("formats") or [None])[0])
        if size:
            estimates[QUALITY_LADDER[0]] = size

    return MediaInfo(
        url=url,
        title=title,
        duration=info.get("duration"),
        uploader=(info.get("uploader") or info.get("channel") or "").strip(),
        thumbnail=info.get("thumbnail"),
        extractor=info.get("extractor_key") or "",
        estimates=estimates,
        audio_bytes=audio_bytes,
        subtitles=_subtitle_options(info),
        audio_tracks=_audio_tracks(info),
        single_format=single,
    )


def _apify_fallback(cfg: Config, url: str) -> MediaInfo | None:
    """Rescue a Threads post through Apify when the free path failed."""
    if not _is_threads(url):
        return None
    try:
        media = apify.fetch_threads_media(cfg, url)
    except apify.ApifyLimitReached:
        log.warning("حد Apify المجاني خلص")
        raise DownloadError(i18n.APIFY_LIMIT) from None
    except apify.ApifyCapReached as exc:
        log.warning("وصلنا لحد استدعاءات Apify: %s", exc)
        raise DownloadError(i18n.APIFY_CAP) from None
    if media is None:
        return None
    post_id = threads_post_id(url) or ""
    size = _head_size({"url": media.video_url})
    estimates = {QUALITY_LADDER[0]: size} if size else {}
    log.info("ثريدز اتحل عن طريق Apify (%s بايت)", size)
    return MediaInfo(
        url=url,
        title=(media.title or f"ثريدز {post_id}").strip(),
        extractor="Apify",
        estimates=estimates,
        single_format=True,
        resolved_url=media.video_url,
        extra_videos=max(0, media.video_count - 1),
    )


def download(
    cfg: Config,
    url: str,
    out_dir: Path,
    *,
    height: int | None = None,
    audio: bool = False,
    audio_lang: str | None = None,
    subtitle: Subtitle | None = None,
    title_override: str | None = None,
    on_progress: ProgressCallback | None = None,
    should_cancel: CancelCheck | None = None,
) -> DownloadedFile:
    """Download one media file into out_dir and return what landed on disk."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = resolve_ffmpeg(cfg)
    target, extra = _target_url(url)
    opts = _base_opts(cfg, out_dir, ffmpeg)
    opts.update(extra)

    if audio:
        if not ffmpeg:
            raise DownloadError("تحويل الصوت محتاج ffmpeg، ومش موجود على الجهاز.")
        opts["format"] = audio_format(audio_lang)
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            },
            {"key": "FFmpegMetadata"},
        ]
    else:
        opts["format"] = video_format(
            height or 1080, need_ffmpeg=bool(ffmpeg), audio_lang=audio_lang
        )
        if ffmpeg:
            opts["merge_output_format"] = "mp4"

    if subtitle is not None:
        opts["writesubtitles"] = not subtitle.auto
        opts["writeautomaticsub"] = subtitle.auto
        opts["subtitleslangs"] = [subtitle.code]
        opts["subtitlesformat"] = "srt/vtt/best"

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
            info = ydl.extract_info(target, download=True)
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

    extras = _pick_subtitles(out_dir, media_path)
    title = (title_override or (info or {}).get("title") or media_path.stem).strip()
    if _is_threads(url):
        title = title_override or f"ثريدز {threads_post_id(url) or ''}".strip()
    if title_override:
        media_path = _rename(media_path, title_override)

    return DownloadedFile(
        path=media_path,
        title=title,
        duration=(info or {}).get("duration"),
        uploader=((info or {}).get("uploader") or "").strip(),
        size=media_path.stat().st_size,
        extras=extras,
    )


def _safe_name(text: str, limit: int = 80) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\n\r\t]+", " ", text or "").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:limit].strip() or "media"


def _rename(path: Path, title: str) -> Path:
    """Give the file a readable name instead of the extractor's placeholder."""
    target = path.with_name(f"{_safe_name(title)}{path.suffix}")
    if target == path:
        return path
    try:
        path.rename(target)
        return target
    except OSError:
        return path


def _pick_file(out_dir: Path) -> Path | None:
    candidates = [
        item
        for item in out_dir.iterdir()
        if item.is_file()
        and item.suffix.lower() not in {".part", ".ytdl", ".json", ".txt"}
        and item.suffix.lower() not in SUBTITLE_EXTS
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda item: item.stat().st_size)


def _pick_subtitles(out_dir: Path, media: Path) -> list[Path]:
    found = [
        item
        for item in out_dir.iterdir()
        if item.is_file() and item.suffix.lower() in SUBTITLE_EXTS
    ]
    if not found:
        return []
    # prefer srt over vtt when both exist
    found.sort(key=lambda p: (p.suffix.lower() != ".srt", p.name))
    return found[:1]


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
    cleaned = re.sub(r"^ERROR:\s*", "", first_line).strip()
    return DownloadError(i18n.ERROR_GENERIC.format(reason=cleaned[:300]))
