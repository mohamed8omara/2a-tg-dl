"""Menu rendering and the subtitle/audio buttons, without touching Telegram."""

from __future__ import annotations

import asyncio
from pathlib import Path

from bot.config import Config
from bot.downloader import AudioTrack, MediaInfo, Subtitle
from bot.handlers import Bot
from bot.platforms import Platform


class StubMessage:
    chat_id = 5
    text = ""

    def __init__(self):
        self.texts = []
        self.markups = []

    async def edit_text(self, text, **kwargs):
        self.texts.append(text)
        self.markups.append(kwargs.get("reply_markup"))
        return self

    async def reply_text(self, text, **kwargs):
        return await self.edit_text(text, **kwargs)


class StubQuery:
    def __init__(self, data, message):
        self.data = data
        self.message = message
        self.answers = 0

    async def answer(self):
        self.answers += 1

    async def edit_message_text(self, text, **kwargs):
        self.message.texts.append(text)
        self.message.markups.append(kwargs.get("reply_markup"))


class StubUser:
    def __init__(self, user_id=111, first_name="محمد"):
        self.id = user_id
        self.first_name = first_name


class StubUpdate:
    def __init__(self, query=None, user=None, message=None):
        self.callback_query = query
        self.effective_user = user or StubUser()
        self.effective_message = message


def _info() -> MediaInfo:
    return MediaInfo(
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title="فيديو تجربة",
        duration=125,
        uploader="قناة",
        estimates={1080: 48 * 1024 * 1024, 720: 22 * 1024 * 1024},
        audio_bytes=4 * 1024 * 1024,
        subtitles=[
            Subtitle(code="ar", name="عربي", auto=True),
            Subtitle(code="en", name="إنجليزي", auto=False),
        ],
        audio_tracks=[
            AudioTrack(code="en", name="إنجليزي"),
            AudioTrack(code="ar", name="عربي"),
        ],
    )


def _bot(owner_file=None, owner_id=None) -> Bot:
    return Bot(
        Config(
            bot_token="1:x",
            owner_file=Path(owner_file or "data/owner.json"),
            owner_id=owner_id,
        )
    )


def _buttons(markup):
    return [b.text for row in markup.inline_keyboard for b in row]


def test_menu_shows_sizes_and_extra_buttons(tmp_path):
    bot = _bot(tmp_path / "owner.json")
    pending = bot.pending.put("u", _info(), user_id=111)
    message = StubMessage()
    asyncio.run(bot._render_menu(message, pending, Platform.YOUTUBE))

    labels = _buttons(message.markups[-1])
    assert "🎬 1080p (≈ 48.0 MB)" in labels
    assert any("720p" in label for label in labels)
    assert "💬 ترجمة" in labels
    assert "🔊 لغة الصوت" in labels


def test_subtitle_menu_then_choice_updates_the_header(tmp_path):
    bot = _bot(tmp_path / "owner.json", owner_id=111)
    pending = bot.pending.put("u", _info(), user_id=111)
    message = StubMessage()

    query = StubQuery(f"sub|{pending.token}", message)
    asyncio.run(bot.on_callback(StubUpdate(query=query), None))
    assert query.answers == 1
    labels = _buttons(message.markups[-1])
    assert any("عربي" in label for label in labels)
    assert "🚫 بدون ترجمة" in labels

    query = StubQuery(f"subp|{pending.token}|ar:auto", message)
    asyncio.run(bot.on_callback(StubUpdate(query=query), None))
    assert pending.subtitle is not None
    assert pending.subtitle.code == "ar"
    assert "الترجمة: عربي" in message.texts[-1]


def test_audio_menu_then_choice(tmp_path):
    bot = _bot(tmp_path / "owner.json", owner_id=111)
    pending = bot.pending.put("u", _info(), user_id=111)
    message = StubMessage()

    query = StubQuery(f"aud|{pending.token}", message)
    asyncio.run(bot.on_callback(StubUpdate(query=query), None))
    labels = _buttons(message.markups[-1])
    assert "إنجليزي" in labels

    query = StubQuery(f"audp|{pending.token}|ar", message)
    asyncio.run(bot.on_callback(StubUpdate(query=query), None))
    assert pending.audio_lang == "ar"
    assert "الصوت: عربي" in message.texts[-1]


def test_no_subtitle_button_when_none_available(tmp_path):
    bot = _bot(tmp_path / "owner.json")
    info = _info()
    info.subtitles = []
    info.audio_tracks = []
    pending = bot.pending.put("u", info, user_id=111)
    message = StubMessage()
    asyncio.run(bot._render_menu(message, pending, Platform.INSTAGRAM))
    labels = _buttons(message.markups[-1])
    assert "💬 ترجمة" not in labels
    assert "🔊 لغة الصوت" not in labels


def test_stranger_is_refused(tmp_path):
    bot = _bot(tmp_path / "owner.json", owner_id=111)
    message = StubMessage()
    update = StubUpdate(user=StubUser(user_id=999), message=message)
    asyncio.run(bot.on_message(update, None))
    assert message.texts and "مش متاح" in message.texts[-1]


def test_owner_is_allowed(tmp_path):
    bot = _bot(tmp_path / "owner.json", owner_id=111)
    message = StubMessage()
    update = StubUpdate(user=StubUser(user_id=111), message=message)
    asyncio.run(bot.on_message(update, None))
    assert message.texts and "مفيش لينك" in message.texts[-1]
