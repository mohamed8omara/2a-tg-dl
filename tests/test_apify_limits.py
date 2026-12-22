"""The Apify fallback can never cost money and never runs without a token."""

from __future__ import annotations

import json

import pytest

from bot import apify, downloader
from bot.config import Config
from tests.test_apify import (
    FailingYDL,
    FakeResponse,
    THREADS_URL,
    easyapi_item,
)


def test_easyapi_uses_exactly_one_run(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout=0):
        calls.append(request.full_url)
        return FakeResponse(json.dumps([easyapi_item(videos=0, images=1)]).encode())

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(bot_token="1:x", apify_token="t")
    assert apify.fetch_threads_media(cfg, THREADS_URL) is None
    assert len(calls) == 1  # a post with no video must not cost a second run


def test_unknown_actor_tries_at_most_two_shapes(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout=0):
        calls.append(request.full_url)
        return FakeResponse(b"[]")

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(bot_token="1:x", apify_token="t", apify_actor="someone/other")
    apify.fetch_threads_media(cfg, THREADS_URL)
    assert len(calls) <= 2


def test_epctex_payload_keeps_residential_proxy():
    payloads = apify._payloads("epctex/threads-video-downloader", THREADS_URL)
    assert len(payloads) == 1
    assert payloads[0]["proxy"]["apifyProxyGroups"] == ["RESIDENTIAL"]


def test_usage_limit_is_reported(monkeypatch):
    import urllib.error

    def fake_urlopen(request, timeout=0):
        raise urllib.error.HTTPError(
            request.full_url,
            402,
            "Payment Required",
            {},
            FakeResponse(b'{"error": "Monthly usage limit exceeded"}'),
        )

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(bot_token="1:x", apify_token="t")
    with pytest.raises(apify.ApifyLimitReached):
        apify.fetch_threads_media(cfg, THREADS_URL)


def test_limit_message_reaches_the_user(monkeypatch):
    import urllib.error

    def fake_urlopen(request, timeout=0):
        raise urllib.error.HTTPError(
            request.full_url, 402, "Payment Required", {}, FakeResponse(b"usage limit")
        )

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FailingYDL)
    cfg = Config(bot_token="1:x", apify_token="t")
    with pytest.raises(downloader.DownloadError) as info:
        downloader.probe(cfg, THREADS_URL)
    assert "حد Apify المجاني خلص" in info.value.message


def test_no_token_never_calls_apify(monkeypatch):
    calls = []

    def fake_urlopen(request, timeout=0):
        calls.append(request.full_url)
        return FakeResponse(b"[]")

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(downloader.yt_dlp, "YoutubeDL", FailingYDL)
    cfg = Config(bot_token="1:x")
    with pytest.raises(downloader.DownloadError):
        downloader.probe(cfg, THREADS_URL)
    assert calls == []
