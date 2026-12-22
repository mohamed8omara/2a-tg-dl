#!/usr/bin/env bash
# ==========================================================
#  2A DL Bot — تثبيت على Termux (أندرويد)
#
#  أمر واحد:
#    pkg install -y git && git clone https://github.com/mohamed8omara/2a-tg-dl.git ~/2a-tg-dl \
#      && bash ~/2a-tg-dl/install-termux.sh
#
#  السكربت آمن لو شغّلته أكتر من مرة: بيحدّث الموجود بدل ما يبوّظه.
# ==========================================================
set -euo pipefail

REPO_URL="https://github.com/mohamed8omara/2a-tg-dl.git"
TARGET="${2A_DL_DIR:-$HOME/2a-tg-dl}"
VENV="$TARGET/.venv"
REQS="$TARGET/requirements-termux.txt"

say() { printf '\n\033[1;36m%s\033[0m\n' "$*"; }
ok() { printf '\033[1;32m✓ %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m! %s\033[0m\n' "$*"; }
die() { printf '\033[1;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

IS_TERMUX=0
if command -v pkg >/dev/null 2>&1 && [ -n "${PREFIX:-}" ]; then
    IS_TERMUX=1
fi

# ---------- 1. الحزم ----------
if [ "$IS_TERMUX" = 1 ]; then
    say "١/٥ بنحدّث حزم Termux…"
    pkg update -y || warn "التحديث رجّع تحذير، هكمل"

    say "٢/٥ بننزّل python و pip و ffmpeg و git و tmux…"
    pkg install -y python python-pip ffmpeg git tmux
    ok "الحزم اتثبتت"
else
    warn "مش Termux (مفيش pkg) — هتخطى خطوة الحزم وأكمل باللي متثبت عندك"
fi

# ---------- 2. بايثون ----------
PY=""
for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
        PY="$candidate"
        break
    fi
done
[ -n "$PY" ] || die "مفيش بايثون. على Termux: pkg install python python-pip"

"$PY" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' \
    || die "محتاج بايثون 3.11 أو أحدث (عندك $("$PY" -V 2>&1)). على Termux: pkg upgrade python"
ok "بايثون: $("$PY" -V 2>&1)"

# ---------- 3. الكود ----------
if [ -d "$TARGET/.git" ]; then
    say "٣/٥ الريبو موجود، بعمل تحديث…"
    git -C "$TARGET" pull --ff-only || warn "التحديث فشل (تعديلات محلية؟) — هكمل بالنسخة الموجودة"
else
    say "٣/٥ بننزّل الكود…"
    git clone --depth 1 "$REPO_URL" "$TARGET"
fi
ok "الكود في $TARGET"

# ---------- 4. المكتبات ----------
say "٤/٥ بنثبت مكتبات البايثون…"
if [ "$IS_TERMUX" = 1 ]; then
    # على Termux بنثبت في حساب المستخدم، ومفيش venv عشان أقل حاجة تتكسر
    "$PY" -m pip install --upgrade --user -r "$REQS" \
        || "$PY" -m pip install --upgrade --user --break-system-packages -r "$REQS" \
        || die "تثبيت المكتبات فشل. جرّب: pkg install python-pip ثم شغّل السكربت تاني"
    RUN_PY="$PY"
else
    if [ ! -x "$VENV/bin/python" ]; then
        "$PY" -m venv "$VENV" || die "مش قادر أعمل venv"
    fi
    "$VENV/bin/python" -m pip install --quiet --upgrade pip
    "$VENV/bin/python" -m pip install --quiet --upgrade -r "$REQS"
    RUN_PY="$VENV/bin/python"
fi
"$RUN_PY" -c 'import telegram, yt_dlp; print("python-telegram-bot", telegram.__version__, "| yt-dlp", yt_dlp.version.__version__)'
ok "المكتبات جاهزة"

# ---------- 5. الإعدادات ----------
say "٥/٥ بنجهّز config.env…"
if [ ! -f "$TARGET/config.env" ]; then
    cp "$TARGET/config.example.env" "$TARGET/config.env"
    ok "اتعمل config.env جديد"
else
    ok "config.env موجود، سيبته زي ما هو"
fi

ffmpeg_path="$(command -v ffmpeg || true)"
if [ -n "$ffmpeg_path" ]; then
    ok "ffmpeg: $ffmpeg_path"
else
    warn "مفيش ffmpeg في PATH — الصوت ودمج الفيديو مش هيشتغلوا. على Termux: pkg install ffmpeg"
fi

if ! grep -qE '^BOT_TOKEN=.+' "$TARGET/config.env"; then
    printf '\n'
    printf '\033[1;33m══════════════════════════════════════════\033[0m\n'
    printf '\033[1;33m  ناقص التوكن — خطوة أخيرة\033[0m\n'
    printf '\033[1;33m══════════════════════════════════════════\033[0m\n'
    printf '\n  الصق التوكن بأمر واحد:\n\n'
    printf '    bash %s/set-token.sh\n\n' "$TARGET"
    printf '  وبعدين شغّل البوت:\n\n'
    printf '    bash %s/run-termux.sh\n\n' "$TARGET"
    exit 0
fi

# ---------- تشغيل ----------
if command -v termux-wake-lock >/dev/null 2>&1; then
    termux-wake-lock 2>/dev/null || true
    trap 'termux-wake-unlock 2>/dev/null || true' EXIT INT TERM
    ok "الوايك لوك شغّال (أندرويد مش هيقفل البوت)"
fi

say "بنشغّل البوت… (Ctrl+C للإيقاف)"
cd "$TARGET"
exec "$RUN_PY" -m bot
