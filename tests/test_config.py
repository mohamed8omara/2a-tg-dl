import pytest

from bot.config import Config, ConfigError, load_config, parse_env_file


def test_parse_env_file(tmp_path):
    path = tmp_path / "config.env"
    path.write_text(
        "# comment\nBOT_TOKEN=123:abc\nMAX_UPLOAD_MB= 50 \n\nQUOTED=\"x y\"\n",
        encoding="utf-8",
    )
    values = parse_env_file(path)
    assert values["BOT_TOKEN"] == "123:abc"
    assert values["MAX_UPLOAD_MB"] == "50"
    assert values["QUOTED"] == "x y"


def test_load_config_requires_token(tmp_path, monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    path = tmp_path / "config.env"
    path.write_text("BOT_TOKEN=\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(path)


def test_load_config_rejects_bad_token(tmp_path, monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    path = tmp_path / "config.env"
    path.write_text("BOT_TOKEN=notatoken\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(path)


def test_load_config_full(tmp_path, monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    path = tmp_path / "config.env"
    path.write_text(
        "BOT_TOKEN=123:abc\nMAX_UPLOAD_MB=2000\nALLOWED_USER_IDS=1, 2,3\nMAX_DURATION_MIN=90\n",
        encoding="utf-8",
    )
    cfg = load_config(path)
    assert cfg.bot_token == "123:abc"
    assert cfg.max_upload_mb == 2000
    assert cfg.max_upload_bytes == 2000 * 1024 * 1024
    assert cfg.allowed_user_ids == [1, 2, 3]
    assert cfg.max_duration_min == 90


def test_is_allowed():
    assert Config(bot_token="1:a").is_allowed(999)
    restricted = Config(bot_token="1:a", allowed_user_ids=[7])
    assert restricted.is_allowed(7)
    assert not restricted.is_allowed(8)


def test_bad_number_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    path = tmp_path / "config.env"
    path.write_text("BOT_TOKEN=1:a\nMAX_UPLOAD_MB=abc\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(path)
