"""Apify is for Threads links only. No other site may ever reach it."""

from __future__ import annotations

import json

import pytest

from bot import apify, downloader
from bot.config import Config

from tests.test_apify import FailingYDL, FakeResponse

OTHER_SITES = [
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://www.tiktok.com/@someone/video/7107337212743830830",
    "https://www.instagram.com/reel/CDUMkliABpa/",
    "https://www.facebook.com/reel/1195289147628387",
    "https://example.com/some/video",
]


@pytest.fixture()
def spy(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout=0):
        calls.append(request.full_url)
        return FakeResponse(json.dumps([{"result": {"medias": []}}]).encode())

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    return calls


@pytest.mark.parametrize("url", OTHER_SITES)
def test_fetch_ignores_non_threads_urls(url, spy):
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    assert apify.fetch_threads_media(cfg, url) is None
    assert spy == []


@pytest.mark.parametrize("url", OTHER_SITES)
def test_probe_never_reaches_apify_for_other_sites(url, spy, monkeypatch):
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FailingYDL)
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    with pytest.raises(downloader.DownloadError):
        downloader.probe(cfg, url)
    assert spy == []


def test_fallback_helper_refuses_other_sites(spy):
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    for url in OTHER_SITES:
        assert downloader._apify_fallback(cfg, url) is None
    assert spy == []


def test_threads_still_uses_apify(spy):
    cfg = Config(bot_token="1:x", apify_token="apify_api_test")
    apify.fetch_threads_media(cfg, "https://www.threads.com/@someone/post/DTUE6rqAHvS/")
    assert len(spy) == 1
