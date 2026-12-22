"""Telegram handlers: link in, file out."""

from __future__ import annotations

import asyncio
import logging
import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from telegram import Message, Update
from telegram.constants import ChatAction, ParseMode
from telegram.error import BadRequest, TelegramError
from telegram.ext import ContextTypes

from . import downloader, i18n
from .access import Access
from .config import Config
from .downloader import AudioTrack, MediaInfo, Subtitle
from .formats import QUALITY_LADDER, build_options, human_size, next_lower
from .keyboards import (
    audio_keyboard,
    cancel_keyboard,
    quality_keyboard,
    subtitle_keyboard,
)
from .platforms import Platform, detect_platform, extract_urls, platform_label

log = logging.getLogger(__name__)

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


@dataclass
class Pending:
    token: str
    url: str
    info: MediaInfo
    user_id: int
    created_at: float = field(default_factory=time.time)
    subtitle: Subtitle | None = None
    audio_lang: str | None = None


class PendingStore:
    """Remembers which link belongs to which button, with a short lifetime."""

    def __init__(self, ttl_seconds: int = 7200, max_items: int = 300):
        self.ttl = ttl_seconds
        self.max_items = max_items
        self._items: dict[str, Pending] = {}

    def put(self, url: str, info: MediaInfo, user_id: int) -> Pending:
        self._sweep()
        token = uuid.uuid4().hex[:10]
        pending = Pending(token=token, url=url, info=info, user_id=user_id)
        self._items[token] = pending
        while len(self._items) > self.max_items:
            self._items.pop(next(iter(self._items)))
        return pending

    def get(self, token: str) -> Pending | None:
        pending = self._items.get(token)
        if pending and time.time() - pending.created_at > self.ttl:
            self._items.pop(token, None)
            return None
        return pending

    def drop(self, token: str) -> None:
        self._items.pop(token, None)

    def _sweep(self) -> None:
        now = time.time()
        for token in [k for k, v in self._items.items() if now - v.created_at > self.ttl]:
            self._items.pop(token, None)


class Bot:
    def __init__(self, cfg: Config, access: Access | None = None):
        self.cfg = cfg
        self.access = access or Access(cfg.owner_file, cfg.allowed_user_ids, cfg.owner_id)
        self.pending = PendingStore()
        self.semaphore = asyncio.Semaphore(cfg.max_concurrent_downloads)
        self.busy_users: set[int] = set()
        self.cancel_flags: dict[str, bool] = {}

    # ---------- access ----------

    def _gate(self, user_id: int) -> bool:
        return self.access.can_use(user_id)

    # ---------- commands ----------

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        message = update.effective_message
        if user is None or message is None:
            return

        if not self.access.configured:
            await message.reply_text(i18n.NOT_CONFIGURED)
            return

        if not self._gate(user.id):
            log.info("مستخدم مرفوض: %s", user.id)
            await message.reply_text(i18n.NOT_ALLOWED)
            return

        name = (user.first_name if user else "") or "يا صاحبي"
        await message.reply_text(i18n.START.format(name=name))

    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        if user is None or not self._gate(user.id):
            return
        await update.effective_message.reply_text(
            i18n.HELP.format(
                max_mb=self.cfg.max_upload_mb, max_min=self.cfg.max_duration_min
            )
        )

    async def whoami(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Always answers, even before the bot is configured: this is how the
        owner finds their own id to put in OWNER_ID."""
        user = update.effective_user
        chat = update.effective_chat
        if user is None:
            return
        owner = self.access.owner
        if owner is None:
            role = "البوت لسه ما اتظبطش (مفيش مالك محدد)"
        elif user.id == owner:
            role = "المالك"
        elif self._gate(user.id):
            role = "مستخدم مسموح"
        else:
            role = "مش مسموح"

        text = f"user id: {user.id}\nchat id: {chat.id}\n{role}"
        if owner is None:
            text += f"\n\nحط السطر ده في config.env وأعد التشغيل:\nOWNER_ID={user.id}"
        await update.effective_message.reply_text(text)

    async def ping(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        if user is None or not self._gate(user.id):
            return
        await update.effective_message.reply_text("شغّال ✅")

    async def adduser(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Owner only: /adduser <id> lets one more person use the bot."""
        user = update.effective_user
        if user is None or user.id != self.access.owner:
            await update.effective_message.reply_text(i18n.OWNER_ONLY)
            return
        args = context.args or []
        if not args or not args[0].lstrip("-").isdigit():
            await update.effective_message.reply_text(
                "اكتب: /adduser 123456789\n(الرقم من /id عند الشخص التاني)"
            )
            return
        target = int(args[0])
        if self.access.add(target):
            await update.effective_message.reply_text(f"تمت الإضافة: {target}")
        else:
            await update.effective_message.reply_text("الرقم ده مضاف بالفعل.")

    async def deluser(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = update.effective_user
        if user is None or user.id != self.access.owner:
            await update.effective_message.reply_text(i18n.OWNER_ONLY)
            return
        args = context.args or []
        if not args or not args[0].lstrip("-").isdigit():
            await update.effective_message.reply_text("اكتب: /deluser 123456789")
            return
        target = int(args[0])
        if self.access.remove(target):
            await update.effective_message.reply_text(f"اتشال: {target}")
        else:
            await update.effective_message.reply_text("الرقم ده مش موجود في القائمة.")

    # ---------- incoming link ----------

    async def on_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.effective_message
        user = update.effective_user
        if message is None or user is None:
            return

        if not self.access.configured:
            await message.reply_text(i18n.NOT_CONFIGURED)
            return
        if not self._gate(user.id):
            log.info("مستخدم مرفوض: %s", user.id)
            await message.reply_text(i18n.NOT_ALLOWED)
            return

        urls = extract_urls(message.text or "", limit=10)
        log.info("رسالة من user=%s chat=%s: %d لينك", user.id, message.chat_id, len(urls))
        if not urls:
            await message.reply_text(i18n.NO_LINK)
            return
        if len(urls) > self.cfg.max_links_per_message:
            await message.reply_text(
                i18n.TOO_MANY_LINKS.format(max=self.cfg.max_links_per_message)
            )
            urls = urls[: self.cfg.max_links_per_message]

        for url in urls:
            context.application.create_task(self._offer(update, context, url))

    async def _offer(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE, url: str
    ) -> None:
        message = update.effective_message
        user = update.effective_user
        platform = detect_platform(url)

        if platform is Platform.OTHER:
            await message.reply_text(i18n.OTHER_SITE)
            return

        status = await message.reply_text(i18n.CHECKING)
        try:
            info = await asyncio.to_thread(downloader.probe, self.cfg, url)
        except downloader.DownloadError as exc:
            await status.edit_text(exc.message)
            return
        except Exception:  # noqa: BLE001
            log.exception("probe failed")
            await status.edit_text(i18n.ERROR_GENERIC.format(reason="خطأ غير متوقع"))
            return

        if info.duration and info.duration > self.cfg.max_duration_min * 60:
            await status.edit_text(
                i18n.TOO_LONG.format(
                    minutes=info.duration // 60, max_min=self.cfg.max_duration_min
                )
            )
            return

        log.info(
            "probe ok: %s | %s | %s | subs=%d audio=%d",
            platform.value,
            info.title[:60],
            info.duration,
            len(info.subtitles),
            len(info.audio_tracks),
        )
        pending = self.pending.put(url, info, user.id)
        await self._render_menu(status, pending, platform)

    async def _render_menu(self, status, pending: Pending, platform=None) -> None:
        info = pending.info
        options = build_options(info.estimates)
        caption = i18n.READY.format(
            title=_escape(info.title), duration=i18n.duration_line(info.duration)
        )
        if info.uploader:
            caption += f"\n<i>{_escape(info.uploader)}</i>"
        if platform is not None:
            caption += f" · {platform_label(platform)}"
        chosen = _chosen_line(pending)
        if chosen:
            caption += f"\n{chosen}"
        if self.cfg.save_local:
            caption += "\n" + i18n.SAVE_LOCAL_HINT

        await status.edit_text(
            caption,
            parse_mode=ParseMode.HTML,
            reply_markup=quality_keyboard(
                pending.token,
                options,
                None if self.cfg.save_local else self.cfg.max_upload_bytes,
                info.audio_bytes,
                single_format=info.single_format,
                subtitles=info.subtitles,
                audio_tracks=info.audio_tracks,
            ),
        )

    # ---------- buttons ----------

    async def on_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        user = update.effective_user
        if query is None or user is None:
            return
        await query.answer()

        if not self.access.configured:
            await query.edit_message_text(i18n.NOT_CONFIGURED)
            return
        if not self._gate(user.id):
            await query.edit_message_text(i18n.NOT_ALLOWED)
            return

        parts = (query.data or "").split("|")
        if len(parts) < 2:
            return
        action, token, *rest = parts
        log.info("زرار: %s من user=%s", action, user.id)

        if action == "c":
            self.cancel_flags[token] = True
            self.pending.drop(token)
            await query.edit_message_text(i18n.CANCELED)
            return

        pending = self.pending.get(token)
        if pending is None:
            await query.edit_message_text(
                "الأزرار دي قديمة. ابعت اللينك تاني وأنا أجهزه."
            )
            return
        if pending.user_id != user.id:
            await query.edit_message_text("الأزرار دي مش بتاعتك.")
            return

        if action == "sub":
            await query.edit_message_text(
                i18n.PICK_SUBTITLE,
                reply_markup=subtitle_keyboard(
                    token, pending.info.subtitles, _sub_key(pending.subtitle)
                ),
            )
            return

        if action == "aud":
            await query.edit_message_text(
                i18n.PICK_AUDIO,
                reply_markup=audio_keyboard(
                    token, pending.info.audio_tracks, pending.audio_lang
                ),
            )
            return

        if action == "subp":
            value = rest[0] if rest else "none"
            pending.subtitle = None if value == "none" else _find_subtitle(
                pending.info.subtitles, value
            )
            await self._render_menu(query.message, pending)
            return

        if action == "audp":
            value = rest[0] if rest else "none"
            pending.audio_lang = None if value == "none" else value
            await self._render_menu(query.message, pending)
            return

        if action == "back":
            await self._render_menu(query.message, pending)
            return

        if action == "q":
            choice = rest[0] if rest else ""
            self.pending.drop(token)
            context.application.create_task(
                self._run_job(query, user.id, pending, choice)
            )

    # ---------- the job ----------

    async def _run_job(self, query, user_id: int, pending: Pending, choice: str) -> None:
        cfg = self.cfg
        message: Message = query.message
        audio = choice == "a"
        height: int | None
        if audio or choice in {"best", ""}:
            height = None
        else:
            try:
                height = int(choice)
            except ValueError:
                await _safe_edit(query, "اختيار مش معروف. ابعت اللينك تاني.")
                return

        if user_id in self.busy_users:
            await query.edit_message_text(i18n.QUEUE_BUSY)
            return
        self.busy_users.add(user_id)
        job_dir = Path(cfg.download_dir) / pending.token

        try:
            try:
                async with self.semaphore:
                    await query.edit_message_text(
                        i18n.DOWNLOADING.format(
                            title=_escape(pending.info.title), percent=0, speed=""
                        ),
                        parse_mode=ParseMode.HTML,
                        reply_markup=cancel_keyboard(pending.token),
                    )
                    await self._chat_action(message, ChatAction.UPLOAD_VIDEO)

                    result, downgraded = await self._download_with_ladder(
                        pending, job_dir, message, audio=audio, height=height
                    )
            except downloader.DownloadError as exc:
                await _safe_edit(query, exc.message)
                return
            except Exception:  # noqa: BLE001
                log.exception("download job failed")
                await _safe_edit(query, i18n.ERROR_GENERIC.format(reason="خطأ غير متوقع"))
                return

            log.info(
                "تم التنزيل: %s (%s) للمستخدم %s",
                result.path.name[:80],
                human_size(result.size),
                user_id,
            )
            if cfg.save_local:
                try:
                    saved = _move_to_phone(result, Path(cfg.save_dir))
                except OSError as exc:
                    log.warning("مش قادر أحفظ على الموبايل: %s", exc)
                    await _safe_edit(query, i18n.SAVE_FAILED.format(dir=cfg.save_dir))
                    return
                log.info(
                    "اتحفظ على الموبايل: %s (%s)", saved, human_size(result.size)
                )
                await _safe_edit(
                    query,
                    i18n.SAVED_LOCAL.format(path=saved, size=human_size(result.size)),
                )
                return

            try:
                await query.edit_message_text(i18n.SENDING)
                caption = f"{result.title}\n📦 {human_size(result.size)}"
                if pending.info.extra_videos:
                    caption += "\n" + i18n.MORE_VIDEOS.format(
                        count=pending.info.extra_videos
                    )
                if downgraded:
                    caption += "\n" + i18n.DOWNGRADED.format(
                        max_mb=cfg.max_upload_mb, height=downgraded
                    )
                await self._send_result(message, result, caption, audio=audio)
                log.info("تم الإرسال لـ chat=%s (%s)", message.chat_id, human_size(result.size))
                done = i18n.DONE_AUDIO if audio else i18n.DONE_VIDEO
                await _safe_edit(query, f"{done} · {human_size(result.size)}")
            except BadRequest as exc:
                log.warning("send failed: %s", exc)
                await _safe_edit(query, i18n.ERROR_GENERIC.format(reason=str(exc)[:200]))
            except TelegramError as exc:
                log.warning("telegram error: %s", exc)
                await _safe_edit(query, i18n.ERROR_GENERIC.format(reason=str(exc)[:200]))
        finally:
            # only after the file has been sent: this removes the temp folder
            self.busy_users.discard(user_id)
            self.cancel_flags.pop(pending.token, None)
            shutil.rmtree(job_dir, ignore_errors=True)

    async def _download_with_ladder(
        self,
        pending: Pending,
        job_dir: Path,
        message: Message,
        *,
        audio: bool,
        height: int | None,
    ) -> tuple[downloader.DownloadedFile, int | None]:
        """Download at the chosen quality, stepping down until it fits Telegram."""
        cfg = self.cfg
        # On the phone the Telegram size limit does not apply: keep the quality asked for.
        max_bytes = None if cfg.save_local else cfg.max_upload_bytes

        if audio:
            result = await self._download_once(
                pending, job_dir, message, audio=True, height=None
            )
            if max_bytes is not None and result.size > max_bytes:
                raise downloader.DownloadError(
                    i18n.TOO_BIG_AUDIO.format(
                        size=human_size(result.size), max_mb=cfg.max_upload_mb
                    )
                )
            return result, None

        if pending.info.single_format:
            result = await self._download_once(
                pending, job_dir, message, audio=False, height=None
            )
            if max_bytes is not None and result.size > max_bytes:
                raise downloader.DownloadError(
                    i18n.TOO_BIG.format(
                        size=human_size(result.size), max_mb=cfg.max_upload_mb
                    )
                )
            return result, None

        ladder: list[int] = []
        current: int | None = height or QUALITY_LADDER[0]
        while current:
            ladder.append(current)
            current = next_lower(current)
        if not ladder:
            ladder = list(QUALITY_LADDER)

        last: downloader.DownloadedFile | None = None
        for index, attempt_height in enumerate(ladder):
            result = await self._download_once(
                pending, job_dir, message, audio=False, height=attempt_height
            )
            last = result
            if max_bytes is None or result.size <= max_bytes:
                return result, None if index == 0 else attempt_height
            shutil.rmtree(job_dir, ignore_errors=True)
            job_dir.mkdir(parents=True, exist_ok=True)
            log.info(
                "file too big (%s), stepping down from %sp", result.size, attempt_height
            )

        raise downloader.DownloadError(
            i18n.TOO_BIG.format(
                size=human_size(last.size if last else 0), max_mb=cfg.max_upload_mb
            )
        )

    async def _download_once(
        self,
        pending: Pending,
        job_dir: Path,
        message: Message,
        *,
        audio: bool,
        height: int | None,
    ) -> downloader.DownloadedFile:
        token = pending.token
        loop = asyncio.get_running_loop()
        state = {"last_edit": 0.0, "last_percent": -1}

        def on_progress(downloaded: int, total: int | None, speed: float | None) -> None:
            now = time.time()
            percent = int(downloaded * 100 / total) if total else 0
            if now - state["last_edit"] < 3 and percent - state["last_percent"] < 10:
                return
            state["last_edit"] = now
            state["last_percent"] = percent
            text = i18n.DOWNLOADING.format(
                title=_escape(pending.info.title),
                percent=percent,
                speed=_progress_tail(downloaded, total, speed),
            )
            asyncio.run_coroutine_threadsafe(_safe_edit_message(message, text), loop)

        return await asyncio.to_thread(
            downloader.download,
            self.cfg,
            pending.info.resolved_url or pending.url,
            job_dir,
            height=height,
            audio=audio,
            audio_lang=pending.audio_lang,
            subtitle=pending.subtitle,
            title_override=pending.info.title,
            on_progress=on_progress,
            should_cancel=lambda: self.cancel_flags.get(token, False),
        )

    async def _send_result(
        self, message: Message, result: downloader.DownloadedFile, caption: str, *, audio: bool
    ) -> None:
        chat_id = message.chat_id
        bot = message.get_bot()
        with open(result.path, "rb") as handle:
            if audio:
                await bot.send_audio(
                    chat_id=chat_id,
                    audio=handle,
                    title=result.title[:64],
                    performer=(result.uploader or "")[:64] or None,
                    duration=int(result.duration) if result.duration else None,
                    caption=caption[:1024],
                )
            elif result.path.suffix.lower() in VIDEO_EXTS:
                try:
                    await bot.send_video(
                        chat_id=chat_id,
                        video=handle,
                        caption=caption[:1024],
                        supports_streaming=True,
                        duration=int(result.duration) if result.duration else None,
                        filename=result.path.name,
                    )
                except BadRequest as exc:
                    log.warning("send_video rejected (%s), sending as document", exc)
                    handle.seek(0)
                    await bot.send_document(
                        chat_id=chat_id,
                        document=handle,
                        caption=caption[:1024],
                        filename=result.path.name,
                    )
            else:
                await bot.send_document(
                    chat_id=chat_id,
                    document=handle,
                    caption=caption[:1024],
                    filename=result.path.name,
                )

        for extra in result.extras:
            with open(extra, "rb") as extra_handle:
                await bot.send_document(
                    chat_id=chat_id,
                    document=extra_handle,
                    caption=f"💬 ترجمة · {extra.suffix.lstrip('.').upper()}",
                    filename=extra.name,
                )

    async def _chat_action(self, message: Message, action: str) -> None:
        try:
            await message.get_bot().send_chat_action(chat_id=message.chat_id, action=action)
        except TelegramError:
            pass


def _sub_key(item: Subtitle | None) -> str | None:
    if item is None:
        return None
    return f"{item.code}:{'auto' if item.auto else 'manual'}"


def _find_subtitle(subtitles: list[Subtitle], value: str) -> Subtitle | None:
    for item in subtitles:
        if _sub_key(item) == value:
            return item
    return None


def _chosen_line(pending: Pending) -> str:
    parts: list[str] = []
    if pending.subtitle is not None:
        auto = " تلقائي" if pending.subtitle.auto else ""
        parts.append(f"💬 الترجمة: {pending.subtitle.name}{auto}")
    if pending.audio_lang:
        parts.append(f"🔊 الصوت: {downloader.lang_name(pending.audio_lang)}")
    return " · ".join(parts)


def _unique_path(folder: Path, name: str) -> Path:
    target = folder / name
    if not target.exists():
        return target
    stem, suffix = target.stem, target.suffix
    for counter in range(2, 1000):
        candidate = folder / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
    return folder / f"{stem}-{int(time.time())}{suffix}"


def _move_to_phone(result: "downloader.DownloadedFile", folder: Path) -> Path:
    """Move the downloaded file (and subtitles) out of the temp folder."""
    folder.mkdir(parents=True, exist_ok=True)
    final = _unique_path(folder, result.path.name)
    shutil.move(str(result.path), str(final))
    for extra in result.extras:
        try:
            shutil.move(str(extra), str(_unique_path(folder, extra.name)))
        except OSError as exc:  # the video is safe; the subtitle is a nice-to-have
            log.warning("مش قادر أنقل الترجمة: %s", exc)
    result.path = final
    return final


def _escape(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _progress_tail(downloaded: int, total: int | None, speed: float | None) -> str:
    parts: list[str] = []
    if speed:
        parts.append(f"{human_size(speed)}/ث")
    if total:
        parts.append(f"{human_size(downloaded)} / {human_size(total)}")
    return (" · " + " · ".join(parts)) if parts else ""


async def _safe_edit(query, text: str) -> None:
    try:
        await query.edit_message_text(text)
    except TelegramError:
        pass


async def _safe_edit_message(message: Message, text: str) -> None:
    try:
        await message.edit_text(text, parse_mode=ParseMode.HTML)
    except TelegramError:
        pass
