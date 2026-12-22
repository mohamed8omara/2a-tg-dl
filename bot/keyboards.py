"""Inline keyboards: quality, subtitles, audio tracks."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .downloader import AudioTrack, Subtitle
from .formats import QualityOption, audio_label


def quality_keyboard(
    token: str,
    options: list[QualityOption],
    max_bytes: int | None,
    audio_bytes: int | None = None,
    *,
    single_format: bool = False,
    subtitles: list[Subtitle] | None = None,
    audio_tracks: list[AudioTrack] | None = None,
) -> InlineKeyboardMarkup:
    """Quality buttons, then the optional subtitle/audio rows, then cancel."""
    rows: list[list[InlineKeyboardButton]] = []

    if single_format:
        only = options[0] if options else None
        label = "⬇️ تحميل الفيديو"
        if only and only.approx_bytes:
            label = f"⬇️ تحميل الفيديو {only.label.split(' ', 2)[-1]}"
        rows.append([InlineKeyboardButton(label, callback_data=f"q|{token}|best")])
    else:
        for option in options:
            fits = (
                max_bytes is None
                or option.approx_bytes is None
                or option.approx_bytes <= max_bytes
            )
            label = option.label if fits else f"{option.label} ⚠️"
            rows.append(
                [InlineKeyboardButton(label, callback_data=f"q|{token}|{option.height}")]
            )

    rows.append(
        [InlineKeyboardButton(audio_label(audio_bytes), callback_data=f"q|{token}|a")]
    )

    extras: list[InlineKeyboardButton] = []
    if subtitles:
        extras.append(InlineKeyboardButton("💬 ترجمة", callback_data=f"sub|{token}"))
    if audio_tracks:
        extras.append(InlineKeyboardButton("🔊 لغة الصوت", callback_data=f"aud|{token}"))
    if extras:
        rows.append(extras)

    rows.append([InlineKeyboardButton("✖️ إلغاء", callback_data=f"c|{token}")])
    return InlineKeyboardMarkup(rows)


def subtitle_keyboard(token: str, subtitles: list[Subtitle], chosen: str | None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for item in subtitles:
        mark = "✅ " if chosen == _sub_key(item) else ""
        label = f"{mark}{item.name}" + (" (تلقائي)" if item.auto else "")
        row.append(
            InlineKeyboardButton(
                label, callback_data=f"subp|{token}|{_sub_key(item)}"
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(
        [
            InlineKeyboardButton(
                "🚫 بدون ترجمة", callback_data=f"subp|{token}|none"
            )
        ]
    )
    rows.append([InlineKeyboardButton("↩️ رجوع", callback_data=f"back|{token}")])
    return InlineKeyboardMarkup(rows)


def audio_keyboard(token: str, tracks: list[AudioTrack], chosen: str | None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for track in tracks:
        mark = "✅ " if chosen == track.code else ""
        rows.append(
            [
                InlineKeyboardButton(
                    f"{mark}{track.name}", callback_data=f"audp|{token}|{track.code}"
                )
            ]
        )
    rows.append(
        [InlineKeyboardButton("🚫 الصوت الأصلي", callback_data=f"audp|{token}|none")]
    )
    rows.append([InlineKeyboardButton("↩️ رجوع", callback_data=f"back|{token}")])
    return InlineKeyboardMarkup(rows)


def cancel_keyboard(token: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("✖️ إلغاء التنزيل", callback_data=f"c|{token}")]]
    )


def _sub_key(item: Subtitle) -> str:
    """Callback-safe key: subtitle codes never contain ':' or '|'."""
    return f"{item.code}:{'auto' if item.auto else 'manual'}"
