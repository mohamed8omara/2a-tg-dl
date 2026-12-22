"""Entry point: `python -m bot` to run, `python -m bot --check` to verify setup."""

from __future__ import annotations

import argparse
import logging
import platform
import sys
from pathlib import Path

from . import __version__, downloader
from .config import Config, ConfigError, load_config


def setup_logging(level: str) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    try:
        from logging.handlers import RotatingFileHandler

        Path("data").mkdir(parents=True, exist_ok=True)
        handlers.append(
            RotatingFileHandler("data/bot.log", maxBytes=2_000_000, backupCount=2, encoding="utf-8")
        )
    except OSError:
        pass

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)


def check(cfg: Config | None, error: str | None, test_url: str | None) -> int:
    import yt_dlp

    print(f"2A DL Bot {__version__}")
    print(f"Python      : {platform.python_version()} ({platform.system()})")
    print(f"yt-dlp      : {yt_dlp.version.__version__}")

    ffmpeg = downloader.resolve_ffmpeg(cfg) if cfg else downloader.resolve_ffmpeg(_dummy())
    print(f"ffmpeg      : {ffmpeg or 'مش موجود (الصوت والدمج مش هيشتغلوا)'}")

    if error:
        print(f"الإعدادات    : ✗ {error}")
    else:
        print("الإعدادات    : ✓")
        print(f"حد الحجم    : {cfg.max_upload_mb} ميجا")
        print(f"أقصى مدة    : {cfg.max_duration_min} دقيقة")
        print(f"كوكيز        : {cfg.cookies_file or 'مفيش'}")
        from .access import Access

        access = Access(cfg.owner_file, cfg.allowed_user_ids, cfg.owner_id)
        owner = access.owner
        if owner is None:
            print("المالك       : ✗ مفيش مالك محدد — البوت مش هيقبل أي حد")
            print("              حط OWNER_ID=<رقمك> في config.env (الرقم من /id)")
        else:
            print(f"المالك       : {owner}  (من OWNER_ID في config.env)")
        extra = [u for u in access.allowed() if u != owner]
        print("مسموح إضافي  : " + (", ".join(str(u) for u in extra) if extra else "مفيش"))
        print(f"حد Apify     : {cfg.apify_monthly_limit} استدعاء/شهر")
        if cfg.save_local:
            folder = Path(cfg.save_dir)
            note = "✓ قابل للكتابة"
            try:
                folder.mkdir(parents=True, exist_ok=True)
                probe = folder / ".2a-write-test"
                probe.write_text("x", encoding="utf-8")
                probe.unlink()
            except OSError as exc:
                note = f"✗ مش قادر أكتب فيه ({exc.strerror or exc}) — شغّل termux-setup-storage"
            print(f"الحفظ المحلي : مفعّل → {folder}  {note}")
        else:
            print("الحفظ المحلي : مقفول (بيرفع على تلجرام)")

    if test_url and cfg:
        print(f"\nبجرّب استخراج بيانات: {test_url}")
        try:
            info = downloader.probe(cfg, test_url)
            print(f"  ✓ {info.title} ({info.duration or '؟'} ثانية)")
        except downloader.DownloadError as exc:
            print(f"  ✗ {exc.message}")
            return 1

    return 0 if not error else 2


def _dummy() -> Config:
    return Config(bot_token="0:check")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="2a-tg-dl", description="Telegram video downloader bot")
    parser.add_argument("--config", help="مسار ملف الإعدادات (افتراضي: config.env)")
    parser.add_argument("--check", action="store_true", help="افحص الإعدادات والأدوات وبعدين اخرج")
    parser.add_argument("--test-url", help="مع --check: جرّب استخراج بيانات لينك")
    args = parser.parse_args(argv)

    cfg: Config | None = None
    error: str | None = None
    try:
        cfg = load_config(args.config)
    except ConfigError as exc:
        error = str(exc)

    if args.check:
        return check(cfg, error, args.test_url)

    if error:
        print(f"مشكلة في الإعدادات: {error}", file=sys.stderr)
        return 2

    setup_logging(cfg.log_level)

    from .access import Access

    if Access(cfg.owner_file, cfg.allowed_user_ids, cfg.owner_id).owner is None:
        print(
            "\n⚠️  OWNER_ID مش متحدد في config.env — البوت مش هيقبل أي حد.\n"
            "    ابعت /id للبوت وهيرد عليك برقمك، حطه في config.env وأعد التشغيل.\n",
            file=sys.stderr,
        )

    from .main import run

    run(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
