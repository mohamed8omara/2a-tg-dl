"""Format selection: quality ladder, yt-dlp format strings, size estimates."""

from __future__ import annotations

from dataclasses import dataclass

# Video heights we offer, best first. The bot walks down this list when a file
# is bigger than the Telegram upload limit.
QUALITY_LADDER: tuple[int, ...] = (1080, 720, 480, 360)
AUDIO_BITRATES: tuple[int, ...] = (192, 128)
MP3_BITRATE_KBPS = 192

QUALITY_LABELS = {
    1080: "1080p",
    720: "720p",
    480: "480p",
    360: "360p",
}

UNKNOWN_SIZE = "الحجم غير معروف"


def _audio_selector(lang: str | None) -> str:
    return f"ba[language={lang}]" if lang else "ba"


def video_format(height: int, need_ffmpeg: bool = True, audio_lang: str | None = None) -> str:
    """yt-dlp format string for a max height and an optional audio language.

    With ffmpeg we take the best video stream up to the height and merge the
    chosen audio. Without ffmpeg we can only accept a single pre-muxed file.
    """
    audio = _audio_selector(audio_lang)
    if not need_ffmpeg:
        if audio_lang:
            return f"b[height<={height}][language={audio_lang}]/b[height<={height}]/b"
        return (
            f"b[height<={height}][ext=mp4]/b[height<={height}]/"
            f"b[ext=mp4]/b"
        )
    return (
        f"bv*[height<={height}][ext=mp4]+{audio}[ext=m4a]/"
        f"b[height<={height}][ext=mp4]/"
        f"bv*[height<={height}]+{audio}/"
        f"b[height<={height}]/b"
    )


def audio_format(lang: str | None = None) -> str:
    if lang:
        return f"ba[language={lang}]/ba/b"
    return "bestaudio/best"


def next_lower(height: int) -> int | None:
    """Next step down the ladder, or None when we are already at the bottom."""
    for candidate in QUALITY_LADDER:
        if candidate < height:
            return candidate
    return None


@dataclass(frozen=True)
class QualityOption:
    height: int
    label: str
    approx_bytes: int | None = None


def human_size(num_bytes: int | float | None) -> str:
    if not num_bytes or num_bytes <= 0:
        return "؟"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _format_bytes(fmt: dict, duration: float | None) -> int | None:
    """Size of one yt-dlp format: reported size, else estimated from bitrate."""
    size = fmt.get("filesize") or fmt.get("filesize_approx")
    if size:
        return int(size)
    bitrate = fmt.get("tbr") or fmt.get("vbr") or fmt.get("abr")
    if bitrate and duration:
        return int(float(bitrate) * 1000 / 8 * float(duration))
    return None


def _is_audio_only(fmt: dict) -> bool:
    return fmt.get("vcodec") in (None, "none") and fmt.get("acodec") not in (None, "none")


def _is_video(fmt: dict) -> bool:
    return fmt.get("vcodec") not in (None, "none")


def best_stream(info: dict, height: int) -> dict | None:
    """The stream yt-dlp will actually pick for a height cap.

    Best video at or below the cap; if the site has nothing that low, the
    lowest stream it has, which is what the format string falls back to.
    """
    formats = [f for f in (info.get("formats") or []) if _is_video(f) and f.get("height")]
    if not formats:
        return None
    candidates = [f for f in formats if f["height"] <= height]
    if candidates:
        return max(candidates, key=lambda f: (f["height"], f.get("tbr") or 0))
    lowest = min(f["height"] for f in formats)
    same = [f for f in formats if f["height"] == lowest]
    return max(same, key=lambda f: f.get("tbr") or 0)


def best_audio_stream(info: dict) -> dict | None:
    audio = [f for f in (info.get("formats") or []) if _is_audio_only(f)]
    if not audio:
        return None
    return max(audio, key=lambda f: f.get("abr") or f.get("tbr") or 0)


def estimate_sizes(info: dict) -> dict[int, int]:
    """Rough file size per height, from the format list yt-dlp returned."""
    formats = info.get("formats") or []
    duration = info.get("duration")

    best_audio = 0
    for fmt in formats:
        if _is_audio_only(fmt):
            size = _format_bytes(fmt, duration)
            if size:
                best_audio = max(best_audio, size)

    estimates: dict[int, int] = {}
    for height in QUALITY_LADDER:
        stream = best_stream(info, height)
        if not stream:
            continue
        size = _format_bytes(stream, duration)
        if size:
            estimates[height] = size + best_audio
    return estimates


def estimate_audio_bytes(info: dict) -> int | None:
    """Expected MP3 size: duration at the target bitrate, else the best audio stream."""
    duration = info.get("duration")
    if duration:
        return int(float(duration) * MP3_BITRATE_KBPS * 1000 / 8)
    best = 0
    for fmt in info.get("formats") or []:
        if _is_audio_only(fmt):
            size = _format_bytes(fmt, None)
            if size:
                best = max(best, size)
    return best or None


def size_suffix(approx_bytes: int | None) -> str:
    if not approx_bytes:
        return f"({UNKNOWN_SIZE})"
    return f"(≈ {human_size(approx_bytes)})"


def build_options(estimates: dict[int, int]) -> list[QualityOption]:
    """One button per quality, each labelled with its estimated size."""
    options: list[QualityOption] = []
    for height in QUALITY_LADDER:
        approx = estimates.get(height)
        name = QUALITY_LABELS.get(height, f"{height}p")
        options.append(
            QualityOption(
                height=height,
                label=f"🎬 {name} {size_suffix(approx)}",
                approx_bytes=approx,
            )
        )
    return options


def audio_label(audio_bytes: int | None) -> str:
    return f"🎵 MP3 صوت {size_suffix(audio_bytes)}"


def fits(approx_bytes: int | None, max_bytes: int) -> bool:
    return approx_bytes is None or approx_bytes <= max_bytes
