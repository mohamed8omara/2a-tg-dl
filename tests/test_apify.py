"""Threads fallback through Apify (only when the free path fails)."""

from __future__ import annotations

import asyncio
import json

import pytest
import yt_dlp

from bot import apify, downloader
from bot.config import Config
from bot.handlers import Bot, Pending

THREADS_URL = "https://www.threads.com/@someone/post/DTUE6rqAHvS/"
CDN = "https://instagram.fsgn2-5.fna.fbcdn.net/o1/v/t16/video.mp4?abc=1"


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def install_response(monkeypatch, payload, record=None):
    body = json.dumps(payload).encode()

    def fake_urlopen(request, timeout=0):
        if record is not None:
            record.append(json.loads(request.data.decode()))
        return FakeResponse(body)

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)


def easyapi_item(videos=1, images=1):
    medias = [
        {
            "url": "https://cdn.example/photo.jpg",
            "type": "image",
            "extension": "jpg",
            "quality": "HD",
        }
    ] * images
    medias += [
        {"url": CDN.replace("video.mp4", f"video{i}.mp4"), "type": "video", "extension": "mp4"}
        for i in range(videos)
    ]
    return {
        "url": THREADS_URL,
        "result": {"url": THREADS_URL, "title": "بوست تجربة", "medias": medias},
    }


def test_no_token_means_no_call(monkeypatch):
    called = []
    install_response(monkeypatch, [easyapi_item()], called)
    cfg = Config(bot_token="1:x")
    assert apify.fetch_threads_media(cfg, THREADS_URL) is None
    assert called == []


def test_easyapi_shape(monkeypatch):
    record = []
    install_response(monkeypatch, [easyapi_item(videos=1, images=2)], record)
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")

    media = apify.fetch_threads_media(cfg, THREADS_URL)
    assert media is not None
    assert "video0.mp4" in media.video_url
    assert media.video_count == 1
    assert media.image_count == 2
    assert media.title == "بوست تجربة"
    assert record[0] == {"links": [THREADS_URL]}


def test_multiple_videos_are_counted(monkeypatch):
    install_response(monkeypatch, [easyapi_item(videos=3, images=0)])
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    media = apify.fetch_threads_media(cfg, THREADS_URL)
    assert media.video_count == 3


def test_epctex_shape(monkeypatch):
    install_response(monkeypatch, [{"sourceUrl": THREADS_URL, "downloadUrl": CDN}])
    cfg = Config(bot_token="1:x", apify_token="apify_api_test", apify_actor="epctex/threads-video-downloader")
    media = apify.fetch_threads_media(cfg, THREADS_URL)
    assert media.video_url == CDN


def test_hipersoft_shape(monkeypatch):
    install_response(monkeypatch, [{"inputUrl": THREADS_URL, "downloadUrls": [CDN]}])
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    media = apify.fetch_threads_media(cfg, THREADS_URL)
    assert media.video_url == CDN


def test_image_only_post_returns_none(monkeypatch):
    item = easyapi_item(videos=0, images=2)
    install_response(monkeypatch, [item])
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    assert apify.fetch_threads_media(cfg, THREADS_URL) is None


def test_actor_name_reaches_the_endpoint(monkeypatch):
    urls = []

    def fake_urlopen(request, timeout=0):
        urls.append(request.full_url)
        return FakeResponse(json.dumps([easyapi_item()]).encode())

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(bot_token="1:x", apify_token="t", apify_actor="hipersoft/threads-downloader")
    apify.fetch_threads_media(cfg, THREADS_URL)
    assert "hipersoft~threads-downloader" in urls[0]


def test_default_actor_is_easyapi(monkeypatch):
    urls = []

    def fake_urlopen(request, timeout=0):
        urls.append(request.full_url)
        return FakeResponse(json.dumps([easyapi_item()]).encode())

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(bot_token="1:x", apify_token="t")
    apify.fetch_threads_media(cfg, THREADS_URL)
    assert "easyapi~threads-post-media-downloader" in urls[0]


def test_network_errors_are_swallowed(monkeypatch):
    def boom(request, timeout=0):
        raise OSError("network down")

    monkeypatch.setattr(apify.urllib.request, "urlopen", boom)
    cfg = Config(bot_token="1:x", apify_token="t")
    assert apify.fetch_threads_media(cfg, THREADS_URL) is None


class FailingYDL:
    def __init__(self, opts):
        self.params = opts

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=True):
        raise yt_dlp.utils.DownloadError("ERROR: Unsupported URL")


def test_probe_falls_back_to_apify(monkeypatch):
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FailingYDL)
    monkeypatch.setattr(apify, "fetch_threads_media", lambda cfg, url: apify.ApifyMedia(CDN, 2, 1, "بوست"))
    monkeypatch.setattr(downloader, "_head_size", lambda fmt, timeout=6.0: 9_000_000)

    cfg = Config(bot_token="1:x", apify_token="t")
    info = downloader.probe(cfg, THREADS_URL)
    assert info.single_format is True
    assert info.resolved_url == CDN
    assert info.estimates[1080] == 9_000_000
    assert info.extra_videos == 1


def test_probe_without_token_raises(monkeypatch):
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FailingYDL)
    cfg = Config(bot_token="1:x")
    with pytest.raises(downloader.DownloadError):
        downloader.probe(cfg, THREADS_URL)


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
        async def send_video(self, **kwargs):
            return True

        async def send_document(self, **kwargs):
            return True

        async def send_audio(self, **kwargs):
            return True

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
            self.texts = []

        async def edit_message_text(self, text, **kwargs):
            self.texts.append(text)

    bot = Bot(Config(bot_token="1:x", download_dir=str(tmp_path / "dl")))
    info = downloader.MediaInfo(
        url=THREADS_URL, title="ثريدز", single_format=True, resolved_url=CDN, extra_videos=2
    )
    pending = Pending(token="tok", url=THREADS_URL, info=info, user_id=1)
    query = StubQuery(StubMessage(StubBot()))
    asyncio.run(bot._run_job(query, 1, pending, "best"))
    assert captured["url"] == CDN
