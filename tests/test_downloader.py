from pathlib import Path

import pytest
import yt_dlp

from bot import downloader
from bot.handlers import PendingStore


def test_translate_cookies():
    err = downloader._translate(
        yt_dlp.utils.DownloadError("ERROR: Sign in to confirm you're not a bot")
    )
    assert err.cookies is True
    assert "تسجيل دخول" in err.message


def test_translate_private():
    err = downloader._translate(yt_dlp.utils.DownloadError("ERROR: Private video"))
    assert "خاص" in err.message


def test_translate_unavailable():
    err = downloader._translate(yt_dlp.utils.DownloadError("ERROR: Video unavailable"))
    assert "مش موجود" in err.message


def test_translate_format():
    err = downloader._translate(
        yt_dlp.utils.DownloadError("ERROR: Requested format is not available")
    )
    assert "الجودة" in err.message


def test_pick_file_ignores_partials(tmp_path: Path):
    (tmp_path / "a.mp4").write_bytes(b"x" * 100)
    (tmp_path / "a.mp4.part").write_bytes(b"x" * 500)
    (tmp_path / "a.info.json").write_text("{}", encoding="utf-8")
    picked = downloader._pick_file(tmp_path)
    assert picked is not None and picked.name == "a.mp4"


def test_pick_file_empty(tmp_path: Path):
    assert downloader._pick_file(tmp_path) is None


def test_pending_store_roundtrip():
    store = PendingStore()
    info = downloader.MediaInfo(url="u", title="t")
    pending = store.put("u", info, user_id=5)
    assert store.get(pending.token) is pending
    store.drop(pending.token)
    assert store.get(pending.token) is None


def test_pending_store_ttl(monkeypatch):
    store = PendingStore(ttl_seconds=1)
    pending = store.put("u", downloader.MediaInfo(url="u", title="t"), user_id=5)
    pending.created_at -= 10
    assert store.get(pending.token) is None


def test_pending_store_evicts_oldest():
    store = PendingStore(max_items=2)
    first = store.put("a", downloader.MediaInfo(url="a", title="a"), user_id=1)
    store.put("b", downloader.MediaInfo(url="b", title="b"), user_id=1)
    store.put("c", downloader.MediaInfo(url="c", title="c"), user_id=1)
    assert store.get(first.token) is None
