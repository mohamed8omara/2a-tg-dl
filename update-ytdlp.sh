#!/usr/bin/env bash
# تحديث yt-dlp لو موقع بقى مش بينزل
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [ -x "$DIR/.venv/bin/python" ]; then
    "$DIR/.venv/bin/python" -m pip install --upgrade yt-dlp
else
    PY=""
    for candidate in python3 python; do
        if command -v "$candidate" >/dev/null 2>&1; then
            PY="$candidate"
            break
        fi
    done
    [ -n "$PY" ] || { printf 'مفيش بايثون. شغّل: bash %s/install-termux.sh\n' "$DIR"; exit 1; }
    "$PY" -m pip install --upgrade --user yt-dlp \
        || "$PY" -m pip install --upgrade --user --break-system-packages yt-dlp
fi

printf '\n✓ yt-dlp اتحدّث.\n'
printf 'أعد تشغيل البوت عشان يشتغل بالنسخة الجديدة:  bash %s/stop.sh && bash %s/run-termux.sh\n\n' "$DIR" "$DIR"
