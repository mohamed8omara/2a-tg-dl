"""The send path is tested with a stub bot, so no network is needed."""

from __future__ import annotations

import asyncio
from pathlib import Path

from bot.downloader import DownloadedFile
from bot.handlers import Bot
from bot.config import Config
from bot.keyboards import quality_keyboard
from bot.formats import build_options


class StubBot:
    def __init__(self):
        self.calls: list[tuple[str, dict]] = []

    async def send_video(self, **kwargs):
        self.calls.append(("video", kwargs))
        return True

    async def send_document(self, **kwargs):
        self.calls.append(("document", kwargs))
        return True

    async def send_audio(self, **kwargs):
        self.calls.append(("audio", kwargs))
        return True


class StubMessage:
    chat_id = 42

    def __init__(self, bot: StubBot):
        self._bot = bot

    def get_bot(self) -> StubBot:
        return self._bot


def _bot() -> Bot:
    return Bot(Config(bot_token="1:x"))


def test_send_video_for_mp4(tmp_path: Path):
    path = tmp_path / "clip.mp4"
    path.write_bytes(b"x" * 10)
    stub = StubBot()
    result = DownloadedFile(path=path, title="Clip", duration=12, uploader="someone", size=10)
    asyncio.run(_bot()._send_result(StubMessage(stub), result, "Clip", audio=False))
    assert stub.calls[0][0] == "video"
    assert stub.calls[0][1]["supports_streaming"] is True
    assert stub.calls[0][1]["chat_id"] == 42


def test_send_document_for_unknown_extension(tmp_path: Path):
    path = tmp_path / "clip.flv"
    path.write_bytes(b"x" * 10)
    stub = StubBot()
    result = DownloadedFile(path=path, title="Clip", size=10)
    asyncio.run(_bot()._send_result(StubMessage(stub), result, "Clip", audio=False))
    assert stub.calls[0][0] == "document"


def test_send_audio(tmp_path: Path):
    path = tmp_path / "song.mp3"
    path.write_bytes(b"x" * 10)
    stub = StubBot()
    result = DownloadedFile(path=path, title="Song", duration=200, uploader="artist", size=10)
    asyncio.run(_bot()._send_result(StubMessage(stub), result, "Song", audio=True))
    assert stub.calls[0][0] == "audio"
    assert stub.calls[0][1]["duration"] == 200


def test_keyboard_callback_data_is_short():
    options = build_options({720: 10 * 1024 * 1024}, 50 * 1024 * 1024)
    markup = quality_keyboard("abcdef1234", options, 50 * 1024 * 1024)
    datas = [button.callback_data for row in markup.inline_keyboard for button in row]
    assert all(len(data.encode()) <= 64 for data in datas)
    assert "q|abcdef1234|a" in datas
    assert "q|abcdef1234|720" in datas
    assert "c|abcdef1234" in datas


def test_keyboard_marks_oversized():
    options = build_options({1080: 80 * 1024 * 1024}, 50 * 1024 * 1024)
    markup = quality_keyboard("t", options, 50 * 1024 * 1024)
    labels = [button.text for row in markup.inline_keyboard for button in row]
    assert any("⚠️" in label for label in labels)
