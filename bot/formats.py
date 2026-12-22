"""Format selection: quality ladder, yt-dlp format strings, size helpers."""

from __future__ import annotations

from dataclasses import dataclass

# Video heights we offer, best first. The bot walks down this list when a file
# is bigger than the Telegram upload limit.
QUALITY_LADDER: tuple[int, ...] = (1080, 720, 480, 360)
AUDIO_BITRATES: tuple[int, ...] = (192, 128)

QUALITY_LABELS = {
    1080: "1080p HD",
    720: "720p",
    480: "480p",
    360: "360p",
}


def video_format(height: int, need_ffmpeg: bool = True) -> str:
    """yt-dlp format string for a max height.

    With ffmpeg we take the best video stream up to the height and merge the
    best audio. Without ffmpeg we can only accept a single pre-muxed file.
    """
    if not need_ffmpeg:
        return (
            f"b[height<={height}][ext=mp4]/b[height<={height}]/"
            f"b[ext=mp4]/b"
        )
    return (
        f"bv*[height<={height}][ext=mp4]+ba[ext=m4a]/"
        f"b[height<={height}][ext=mp4]/"
        f"bv*[height<={height}]+ba/"
        f"b[height<={height}]/b"
    )


def audio_format() -> str:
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


def estimate_sizes(info: dict) -> dict[int, int]:
    """Rough file size per height, from the format list yt-dlp returned."""
    formats = info.get("formats") or []
    best_audio = 0
    for fmt in formats:
        if fmt.get("vcodec") in (None, "none") and fmt.get("acodec") not in (None, "none"):
            size = fmt.get("filesize") or fmt.get("filesize_approx") or 0
            best_audio = max(best_audio, int(size))

    estimates: dict[int, int] = {}
    for height in QUALITY_LADDER:
        best = 0
        for fmt in formats:
            fmt_height = fmt.get("height")
            if not fmt_height or fmt_height > height:
                continue
            if fmt.get("vcodec") in (None, "none"):
                continue
            size = fmt.get("filesize") or fmt.get("filesize_approx") or 0
            if size:
                best = max(best, int(size))
        if best:
            estimates[height] = best + best_audio
    return estimates


def build_options(estimates: dict[int, int], max_bytes: int) -> list[QualityOption]:
    """Quality buttons for a video, marking the ones that fit the upload limit."""
    options: list[QualityOption] = []
    for height in QUALITY_LADDER:
        approx = estimates.get(height)
        label = QUALITY_LABELS.get(height, f"{height}p")
        if approx:
            label = f"{label} · ~{human_size(approx)}"
        options.append(QualityOption(height=height, label=label, approx_bytes=approx))
    return options


def fits(approx_bytes: int | None, max_bytes: int) -> bool:
    return approx_bytes is None or approx_bytes <= max_bytes
