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
    options = build_options({720: 10 * 1024 * 1024})
    markup = quality_keyboard("abcdef1234", options, 50 * 1024 * 1024, 4_000_000)
    datas = [button.callback_data for row in markup.inline_keyboard for button in row]
    assert all(len(data.encode()) <= 64 for data in datas)
    assert "q|abcdef1234|a" in datas
    assert "q|abcdef1234|720" in datas
    assert "c|abcdef1234" in datas


def test_keyboard_marks_oversized():
    options = build_options({1080: 80 * 1024 * 1024})
    markup = quality_keyboard("t", options, 50 * 1024 * 1024, None)
    labels = [button.text for row in markup.inline_keyboard for button in row]
    assert any("⚠️" in label for label in labels)
    assert any("الحجم غير معروف" in label for label in labels)


class RecordingBot(StubBot):
    async def send_chat_action(self, **kwargs):
        return True

    async def send_video(self, **kwargs):
        handle = kwargs["video"]
        data = handle.read()
        self.calls.append(("video", {"bytes": len(data), **{k: v for k, v in kwargs.items() if k != "video"}}))
        return True


class FakeQuery:
    def __init__(self, message):
        self.message = message
        self.edits: list[str] = []

    async def edit_message_text(self, text, **kwargs):
        self.edits.append(text)


def test_run_job_keeps_file_until_after_send(tmp_path, monkeypatch):
    """Regression: the temp folder must not be deleted before the upload."""
    from bot import downloader as dl
    from bot.handlers import Pending

    def fake_download(cfg, url, out_dir, **kwargs):
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "clip.mp4"
        path.write_bytes(b"x" * 4096)
        return dl.DownloadedFile(path=path, title="Clip", size=4096)

    monkeypatch.setattr(dl, "download", fake_download)
    cfg = Config(bot_token="1:x", download_dir=str(tmp_path / "dl"))
    bot = Bot(cfg)
    pending = Pending(
        token="tok123", url="u", info=dl.MediaInfo(url="u", title="Clip"), user_id=1
    )
    stub = RecordingBot()
    query = FakeQuery(StubMessage(stub))

    asyncio.run(bot._run_job(query, 1, pending, "720"))

    assert stub.calls and stub.calls[0][0] == "video"
    assert stub.calls[0][1]["bytes"] == 4096
    assert not (tmp_path / "dl" / "tok123").exists()
    assert 1 not in bot.busy_users


def test_run_job_reports_download_error(tmp_path, monkeypatch):
    from bot import downloader as dl
    from bot.handlers import Pending

    def failing(cfg, url, out_dir, **kwargs):
        raise dl.DownloadError("الفيديو مش موجود أو اتحذف.")

    monkeypatch.setattr(dl, "download", failing)
    cfg = Config(bot_token="1:x", download_dir=str(tmp_path / "dl"))
    bot = Bot(cfg)
    pending = Pending(token="t2", url="u", info=dl.MediaInfo(url="u", title="X"), user_id=2)
    stub = RecordingBot()
    query = FakeQuery(StubMessage(stub))
    asyncio.run(bot._run_job(query, 2, pending, "480"))
    assert any("مش موجود" in text for text in query.edits)
    assert not stub.calls


def test_ladder_steps_down_when_file_too_big(tmp_path, monkeypatch):
    from bot import downloader as dl
    from bot.handlers import Pending

    sizes = {1080: 80 * 1024 * 1024, 720: 60 * 1024 * 1024, 480: 10 * 1024 * 1024}

    def fake_download(cfg, url, out_dir, **kwargs):
        height = kwargs.get("height")
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"clip_{height}.mp4"
        path.write_bytes(b"x" * 16)
        return dl.DownloadedFile(path=path, title="Clip", size=sizes[height])

    monkeypatch.setattr(dl, "download", fake_download)
    cfg = Config(bot_token="1:x", max_upload_mb=50, download_dir=str(tmp_path / "dl"))
    bot = Bot(cfg)
    pending = Pending(token="lad", url="u", info=dl.MediaInfo(url="u", title="Clip"), user_id=3)
    stub = RecordingBot()
    query = FakeQuery(StubMessage(stub))

    asyncio.run(bot._run_job(query, 3, pending, "1080"))

    assert stub.calls[0][0] == "video"
    assert "480p" in stub.calls[0][1]["caption"]
    assert not (tmp_path / "dl" / "lad").exists()


def test_ladder_gives_up_and_reports_size(tmp_path, monkeypatch):
    from bot import downloader as dl
    from bot.handlers import Pending

    def fake_download(cfg, url, out_dir, **kwargs):
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "big.mp4"
        path.write_bytes(b"x" * 16)
        return dl.DownloadedFile(path=path, title="Clip", size=90 * 1024 * 1024)

    monkeypatch.setattr(dl, "download", fake_download)
    cfg = Config(bot_token="1:x", max_upload_mb=50, download_dir=str(tmp_path / "dl"))
    bot = Bot(cfg)
    pending = Pending(token="big", url="u", info=dl.MediaInfo(url="u", title="Clip"), user_id=4)
    stub = RecordingBot()
    query = FakeQuery(StubMessage(stub))
    asyncio.run(bot._run_job(query, 4, pending, "360"))
    assert not stub.calls
    assert any("أكبر من حد تلجرام" in text for text in query.edits)
