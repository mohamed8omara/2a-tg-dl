"""Threads fallback through Apify (only when the free path fails)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
import yt_dlp

from bot import apify, downloader
from bot.config import Config
from bot.handlers import Bot, Pending

THREADS_URL = "https://www.threads.com/@someone/post/DTUE6rqAHvS/"
APIFY_LINK = "https://api.apify.com/v2/key-value-stores/abc/records/DTUE6rqAHvS"


class FailingYDL:
    def __init__(self, opts):
        self.params = opts

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=True):
        raise yt_dlp.utils.DownloadError("ERROR: Unsupported URL")


@pytest.fixture()
def failing_extractor(monkeypatch):
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FailingYDL)


def test_no_token_means_no_fallback(failing_extractor, monkeypatch):
    cfg = Config(bot_token="1:x")
    assert apify.fetch_threads_video(cfg, THREADS_URL) is None
    with pytest.raises(downloader.DownloadError):
        downloader.probe(cfg, THREADS_URL)


def test_fallback_returns_a_direct_link(failing_extractor, monkeypatch):
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    monkeypatch.setattr(apify, "fetch_threads_video", lambda cfg, url: APIFY_LINK)
    monkeypatch.setattr(downloader, "_head_size", lambda fmt, timeout=6.0: 9_000_000)

    info = downloader.probe(cfg, THREADS_URL)
    assert info.single_format is True
    assert info.resolved_url == APIFY_LINK
    assert info.estimates[1080] == 9_000_000
    assert info.title.startswith("ثريدز")


def test_apify_response_shapes(monkeypatch):
    class FakeResponse:
        def __init__(self, payload):
            self.payload = payload

        def read(self):
            return self.payload

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    import json as jsonlib

    payload = jsonlib.dumps([{"sourceUrl": THREADS_URL, "downloadUrl": APIFY_LINK}]).encode()

    def fake_urlopen(request, timeout=0):
        return FakeResponse(payload)

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    assert apify.fetch_threads_video(cfg, THREADS_URL) == APIFY_LINK


def test_apify_errors_are_swallowed(monkeypatch):
    def boom(request, timeout=0):
        raise OSError("network down")

    monkeypatch.setattr(apify.urllib.request, "urlopen", boom)
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    assert apify.fetch_threads_video(cfg, THREADS_URL) is None


def test_job_downloads_the_resolved_url(tmp_path, monkeypatch):
    captured = {}

    def fake_download(cfg, url, out_dir, **kwargs):
        captured["url"] = url
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "clip.mp4"
        path.write_bytes(b"x" * 8)
        return downloader.DownloadedFile(path=path, title="ثريدز", size=8)

    monkeypatch.setattr(downloader, "download", fake_download)

    class StubBot:
        def __init__(self):
            self.calls = []

        async def send_video(self, **kwargs):
            self.calls.append("video")

        async def send_document(self, **kwargs):
            self.calls.append("document")

        async def send_audio(self, **kwargs):
            self.calls.append("audio")

        async def send_chat_action(self, **kwargs):
            return True

    class StubMessage:
        chat_id = 1

        def __init__(self, bot):
            self._bot = bot

        def get_bot(self):
            return self._bot

    class StubQuery:
        def __init__(self, message):
            self.message = message

        async def edit_message_text(self, text, **kwargs):
            return True

    bot = Bot(Config(bot_token="1:x", download_dir=str(tmp_path / "dl")))
    info = downloader.MediaInfo(
        url=THREADS_URL, title="ثريدز", single_format=True, resolved_url=APIFY_LINK
    )
    pending = Pending(token="tok", url=THREADS_URL, info=info, user_id=1)
    stub = StubBot()
    asyncio.run(bot._run_job(StubQuery(StubMessage(stub)), 1, pending, "best"))
    assert captured["url"] == APIFY_LINK
