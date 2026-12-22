"""SAVE_LOCAL: download to the phone instead of uploading to Telegram."""

from __future__ import annotations

import asyncio

from bot import downloader as dl
from bot.config import Config, load_config
from bot.handlers import Bot, Pending

from .test_send import FakeQuery, RecordingBot, StubMessage


def _pending(token: str = "loc") -> Pending:
    return Pending(
        token=token, url="u", info=dl.MediaInfo(url="u", title="Clip"), user_id=1
    )


def _fake_download(sizes=None):
    sizes = sizes or {}

    def inner(cfg, url, out_dir, **kwargs):
        height = kwargs.get("height")
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "clip.mp4"
        path.write_bytes(b"x" * 32)
        return dl.DownloadedFile(path=path, title="Clip", size=sizes.get(height, 32))

    return inner


def test_save_local_writes_to_phone_and_skips_telegram(tmp_path, monkeypatch):
    monkeypatch.setattr(dl, "download", _fake_download())
    phone = tmp_path / "phone"
    cfg = Config(bot_token="1:x", download_dir=str(tmp_path / "dl"), save_local=True, save_dir=phone)
    bot = Bot(cfg)
    stub = RecordingBot()
    query = FakeQuery(StubMessage(stub))

    asyncio.run(bot._run_job(query, 1, _pending(), "720"))

    assert stub.calls == []  # nothing uploaded
    saved = phone / "clip.mp4"
    assert saved.is_file()
    assert any(str(saved) in text for text in query.edits)
    assert not (tmp_path / "dl" / "loc").exists()  # temp folder cleaned


def test_save_local_keeps_the_chosen_quality(tmp_path, monkeypatch):
    """No step-down for the Telegram limit when the file stays on the phone."""
    calls = []

    def inner(cfg, url, out_dir, **kwargs):
        calls.append(kwargs.get("height"))
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "clip.mp4"
        path.write_bytes(b"x" * 32)
        return dl.DownloadedFile(path=path, title="Clip", size=900 * 1024 * 1024)

    monkeypatch.setattr(dl, "download", inner)
    cfg = Config(
        bot_token="1:x",
        max_upload_mb=50,
        download_dir=str(tmp_path / "dl"),
        save_local=True,
        save_dir=tmp_path / "phone",
    )
    bot = Bot(cfg)
    query = FakeQuery(StubMessage(RecordingBot()))

    asyncio.run(bot._run_job(query, 2, _pending("big"), "1080"))

    assert calls == [1080]  # downloaded once, at the quality asked for
    assert (tmp_path / "phone" / "clip.mp4").is_file()


def test_save_local_never_overwrites_an_existing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(dl, "download", _fake_download())
    phone = tmp_path / "phone"
    phone.mkdir()
    (phone / "clip.mp4").write_bytes(b"old")
    cfg = Config(bot_token="1:x", download_dir=str(tmp_path / "dl"), save_local=True, save_dir=phone)
    bot = Bot(cfg)

    asyncio.run(bot._run_job(FakeQuery(StubMessage(RecordingBot())), 3, _pending("dup"), "720"))

    assert (phone / "clip.mp4").read_bytes() == b"old"
    assert (phone / "clip (2).mp4").is_file()


def test_save_local_failure_tells_the_user_about_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(dl, "download", _fake_download())
    blocker = tmp_path / "blocked"
    blocker.write_text("not a folder")
    cfg = Config(
        bot_token="1:x",
        download_dir=str(tmp_path / "dl"),
        save_local=True,
        save_dir=blocker / "2A-DL",
    )
    bot = Bot(cfg)
    query = FakeQuery(StubMessage(RecordingBot()))

    asyncio.run(bot._run_job(query, 4, _pending("bad"), "720"))

    assert any("termux-setup-storage" in text for text in query.edits)


def test_config_reads_save_local(tmp_path):
    env = tmp_path / "config.env"
    env.write_text("BOT_TOKEN=1:x\nSAVE_LOCAL=1\nSAVE_DIR=/sdcard/Download/2A-DL\n", encoding="utf-8")
    cfg = load_config(env)
    assert cfg.save_local is True
    assert str(cfg.save_dir) == "/sdcard/Download/2A-DL"


def test_config_save_local_off_by_default(tmp_path):
    env = tmp_path / "config.env"
    env.write_text("BOT_TOKEN=1:x\n", encoding="utf-8")
    assert load_config(env).save_local is False


def test_menu_hides_the_telegram_limit_warning_when_saving_locally(tmp_path):
    from bot.handlers import Bot
    from bot.keyboards import quality_keyboard
    from bot.formats import build_options

    options = build_options({1080: 400 * 1024 * 1024})
    markup = quality_keyboard("t", options, None, None)
    labels = [b.text for row in markup.inline_keyboard for b in row]
    assert not any("⚠️" in label for label in labels)
