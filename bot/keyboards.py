"""Inline keyboards for the quality choice."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .formats import QualityOption


def quality_keyboard(token: str, options: list[QualityOption], max_bytes: int) -> InlineKeyboardMarkup:
    """Video quality buttons (two per row) plus audio and cancel."""
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for option in options:
        fits = option.approx_bytes is None or option.approx_bytes <= max_bytes
        label = option.label if fits else f"{option.label} ⚠️"
        row.append(InlineKeyboardButton(label, callback_data=f"q|{token}|{option.height}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    rows.append(
        [InlineKeyboardButton("🎵 صوت MP3", callback_data=f"q|{token}|a")]
    )
    rows.append([InlineKeyboardButton("✖️ إلغاء", callback_data=f"c|{token}")])
    return InlineKeyboardMarkup(rows)


def cancel_keyboard(token: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("✖️ إلغاء التنزيل", callback_data=f"c|{token}")]]
    )
