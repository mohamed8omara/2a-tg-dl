"""Load and validate bot settings from config.env / environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(Exception):
    """Raised when the configuration is missing or invalid."""


DEFAULT_CONFIG_FILE = "config.env"


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse a simple KEY=VALUE file. Blank lines and #comments are ignored."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def _as_int(name: str, value: str, default: int, minimum: int = 0) -> int:
    if value.strip() == "":
        return default
    try:
        parsed = int(value.strip())
    except ValueError as exc:
        raise ConfigError(f"{name} لازم يكون رقم صحيح، مش {value!r}") from exc
    if parsed < minimum:
        raise ConfigError(f"{name} لازم يكون {minimum} أو أكبر")
    return parsed


def _as_optional_id(value: str) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ConfigError(f"OWNER_ID لازم يكون رقم تلجرام صحيح، مش {value!r}") from exc


def _as_bool(value: str, default: bool = False) -> bool:
    text = (value or "").strip().lower()
    if not text:
        return default
    return text in {"1", "true", "yes", "on", "y", "نعم", "شغال"}


def _default_save_dir() -> Path:
    """Where downloaded files go on the phone when SAVE_LOCAL is on."""
    shared = Path("/sdcard/Download")
    if shared.is_dir():
        return shared / "2A-DL"
    return Path("downloads")


def _as_ids(value: str) -> list[int]:
    ids: list[int] = []
    for chunk in value.replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            ids.append(int(chunk))
        except ValueError as exc:
            raise ConfigError(f"ALLOWED_USERS فيه قيمة مش رقم: {chunk!r}") from exc
    return ids


@dataclass(frozen=True)
class Config:
    bot_token: str
    max_upload_mb: int = 50
    max_duration_min: int = 120
    max_concurrent_downloads: int = 2
    max_links_per_message: int = 3
    allowed_user_ids: list[int] = field(default_factory=list)
    owner_file: Path = Path("data/owner.json")
    owner_id: int | None = None
    apify_monthly_limit: int = 100
    apify_usage_file: Path = Path("data/apify_usage.json")
    cookies_file: Path | None = None
    download_dir: Path = Path("downloads")
    save_local: bool = False
    save_dir: Path = Path("/sdcard/Download/2A-DL")
    log_level: str = "INFO"
    telegram_api_base: str = ""
    ffmpeg_path: str = ""
    apify_token: str = ""
    apify_actor: str = ""

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    def is_allowed(self, user_id: int) -> bool:
        return not self.allowed_user_ids or user_id in self.allowed_user_ids


def load_config(env_path: str | Path | None = None) -> Config:
    """Read config.env (if present) then let real environment variables win."""
    path = Path(env_path or os.environ.get("BOT_CONFIG", DEFAULT_CONFIG_FILE))
    values = parse_env_file(path)
    for key, value in os.environ.items():
        if key.isupper() and value != "":
            values[key] = value

    token = values.get("BOT_TOKEN", "").strip()
    if not token:
        raise ConfigError(
            "مفيش توكن. حط التوكن في ملف config.env في السطر BOT_TOKEN=... "
            "أو في متغير البيئة BOT_TOKEN."
        )
    if ":" not in token:
        raise ConfigError("التوكن شكله مش صح (لازم يكون فيه ':' زي ما BotFather بيبعته).")

    cookies_raw = values.get("COOKIES_FILE", "").strip()
    cookies = Path(cookies_raw).expanduser() if cookies_raw else None
    if cookies is not None and not cookies.is_file():
        raise ConfigError(f"ملف الكوكيز مش موجود: {cookies}")

    return Config(
        bot_token=token,
        max_upload_mb=_as_int("MAX_UPLOAD_MB", values.get("MAX_UPLOAD_MB", ""), 50, 1),
        max_duration_min=_as_int(
            "MAX_DURATION_MIN", values.get("MAX_DURATION_MIN", ""), 120, 1
        ),
        max_concurrent_downloads=_as_int(
            "MAX_CONCURRENT_DOWNLOADS", values.get("MAX_CONCURRENT_DOWNLOADS", ""), 2, 1
        ),
        max_links_per_message=_as_int(
            "MAX_LINKS_PER_MESSAGE", values.get("MAX_LINKS_PER_MESSAGE", ""), 3, 1
        ),
        allowed_user_ids=_as_ids(
            values.get("ALLOWED_USERS") or values.get("ALLOWED_USER_IDS", "")
        ),
        owner_file=Path(values.get("OWNER_FILE") or "data/owner.json"),
        owner_id=_as_optional_id(values.get("OWNER_ID", "")),
        apify_monthly_limit=_as_int(
            "APIFY_MONTHLY_LIMIT", values.get("APIFY_MONTHLY_LIMIT", ""), 100, 0
        ),
        apify_usage_file=Path(values.get("APIFY_USAGE_FILE") or "data/apify_usage.json"),
        cookies_file=cookies,
        download_dir=Path(values.get("DOWNLOAD_DIR", "downloads") or "downloads"),
        save_local=_as_bool(values.get("SAVE_LOCAL", "")),
        save_dir=(
            Path(values["SAVE_DIR"]).expanduser()
            if values.get("SAVE_DIR", "").strip()
            else _default_save_dir()
        ),
        log_level=values.get("LOG_LEVEL", "INFO").upper() or "INFO",
        telegram_api_base=values.get("TELEGRAM_API_BASE", "").strip(),
        ffmpeg_path=values.get("FFMPEG_PATH", "").strip(),
        apify_token=values.get("APIFY_TOKEN", "").strip(),
        apify_actor=values.get("APIFY_ACTOR", "").strip(),
    )
