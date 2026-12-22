"""Inline keyboards for the quality choice."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .formats import QualityOption, audio_label


def quality_keyboard(
    token: str,
    options: list[QualityOption],
    max_bytes: int,
    audio_bytes: int | None = None,
) -> InlineKeyboardMarkup:
    """One row per quality (with its size), then audio and cancel."""
    rows: list[list[InlineKeyboardButton]] = []
    for option in options:
        fits = option.approx_bytes is None or option.approx_bytes <= max_bytes
        label = option.label if fits else f"{option.label} ⚠️"
        rows.append(
            [InlineKeyboardButton(label, callback_data=f"q|{token}|{option.height}")]
        )

    rows.append(
        [InlineKeyboardButton(audio_label(audio_bytes), callback_data=f"q|{token}|a")]
    )
    rows.append([InlineKeyboardButton("✖️ إلغاء", callback_data=f"c|{token}")])
    return InlineKeyboardMarkup(rows)


def cancel_keyboard(token: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("✖️ إلغاء التنزيل", callback_data=f"c|{token}")]]
    )
