"""The bot caps its own Apify usage, on top of Apify's free plan."""

from __future__ import annotations

import json

import pytest

from bot import apify
from bot.config import Config


def test_counter_increments(tmp_path):
    tracker = apify.UsageTracker(tmp_path / "usage.json", 3)
    assert tracker.count() == 0
    assert tracker.take() == 1
    assert tracker.take() == 2
    assert tracker.count() == 2


def test_cap_blocks_before_spending(tmp_path):
    tracker = apify.UsageTracker(tmp_path / "usage.json", 2)
    tracker.take()
    tracker.take()
    with pytest.raises(apify.ApifyCapReached):
        tracker.take()
    assert tracker.count() == 2


def test_new_month_resets(tmp_path):
    path = tmp_path / "usage.json"
    path.write_text(json.dumps({"month": "2020-01", "count": 99}), encoding="utf-8")
    tracker = apify.UsageTracker(path, 2)
    assert tracker.count() == 0
    assert tracker.take() == 1


def test_zero_limit_means_no_cap(tmp_path):
    tracker = apify.UsageTracker(tmp_path / "usage.json", 0)
    for _ in range(5):
        tracker.take()
    assert tracker.count() == 5


def test_counter_file_is_private(tmp_path):
    tracker = apify.UsageTracker(tmp_path / "usage.json", 5)
    tracker.take()
    assert oct(tracker.path.stat().st_mode)[-3:] == "600"


def test_cap_stops_the_call_before_any_request(tmp_path, monkeypatch):
    calls = []

    class Resp:
        def read(self):
            return b"[]"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(request, timeout=0):
        calls.append(request.full_url)
        return Resp()

    monkeypatch.setattr(apify.urllib.request, "urlopen", fake_urlopen)
    cfg = Config(
        bot_token="1:x",
        apify_token="t",
        apify_monthly_limit=1,
        apify_usage_file=tmp_path / "usage.json",
    )
    url = "https://www.threads.com/@someone/post/DTUE6rqAHvS/"
    assert apify.fetch_threads_media(cfg, url) is None
    assert len(calls) == 1

    with pytest.raises(apify.ApifyCapReached):
        apify.fetch_threads_media(cfg, url)
    assert len(calls) == 1  # the blocked call never reached the network
