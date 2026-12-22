"""The download options and the subtitle delivery are wired correctly."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from bot import downloader
from bot.config import Config
from bot.downloader import DownloadedFile, Subtitle
from bot.handlers import Bot


class CaptureYDL:
    """Stand-in for yt_dlp.YoutubeDL that records the options it was given."""

    captured: dict = {}

    def __init__(self, opts):
        self.params = opts
        CaptureYDL.captured = opts

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=True):
        return {"title": "Clip", "id": "x", "duration": 10, "extractor_key": "Youtube"}


@pytest.fixture()
def fake_ytdlp(monkeypatch, tmp_path):
    def fake_download(self, url, download=True):
        out = Path(self.params["paths"]["home"])
        out.mkdir(parents=True, exist_ok=True)
        (out / "clip.mp4").write_bytes(b"x" * 32)
        return {"title": "Clip", "id": "x", "duration": 10, "extractor_key": "Youtube"}

    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", CaptureYDL)
    monkeypatch.setattr(CaptureYDL, "extract_info", fake_download)
    return CaptureYDL


def test_subtitle_options_are_passed(fake_ytdlp, tmp_path):
    cfg = Config(bot_token="1:x")
    sub = Subtitle(code="ar", name="عربي", auto=True)
    downloader.download(
        cfg,
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        tmp_path,
        height=720,
        subtitle=sub,
    )
    opts = fake_ytdlp.captured
    assert opts["subtitleslangs"] == ["ar"]
    assert opts["writeautomaticsub"] is True
    assert opts["writesubtitles"] is False


def test_manual_subtitle_uses_writesubtitles(fake_ytdlp, tmp_path):
    cfg = Config(bot_token="1:x")
    sub = Subtitle(code="en", name="إنجليزي", auto=False)
    downloader.download(
        cfg, "https://www.youtube.com/watch?v=dQw4w9WgXcQ", tmp_path, height=480, subtitle=sub
    )
    opts = fake_ytdlp.captured
    assert opts["writesubtitles"] is True
    assert opts["writeautomaticsub"] is False


def test_audio_language_is_passed(fake_ytdlp, tmp_path):
    cfg = Config(bot_token="1:x")
    downloader.download(
        cfg, "https://www.youtube.com/watch?v=dQw4w9WgXcQ", tmp_path, height=720, audio_lang="ar"
    )
    assert "ba[language=ar]" in fake_ytdlp.captured["format"]


class DocBot:
    def __init__(self):
        self.calls = []

    async def send_video(self, **kwargs):
        self.calls.append(("video", kwargs))
        return True

    async def send_document(self, **kwargs):
        kwargs["document"].read()
        self.calls.append(("document", kwargs))
        return True

    async def send_audio(self, **kwargs):
        self.calls.append(("audio", kwargs))
        return True


class DocMessage:
    chat_id = 7

    def __init__(self, bot):
        self._bot = bot

    def get_bot(self):
        return self._bot


def test_subtitle_file_is_sent_after_the_video(tmp_path):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"v" * 10)
    subtitle = tmp_path / "clip.ar.srt"
    subtitle.write_text("1\n00:00 --> 00:01\nhi\n", encoding="utf-8")

    result = DownloadedFile(path=video, title="Clip", size=10, extras=[subtitle])
    bot = Bot(Config(bot_token="1:x"))
    stub = DocBot()
    asyncio.run(bot._send_result(DocMessage(stub), result, "Clip", audio=False))

    assert [call[0] for call in stub.calls] == ["video", "document"]
    assert "ترجمة" in stub.calls[1][1]["caption"]
