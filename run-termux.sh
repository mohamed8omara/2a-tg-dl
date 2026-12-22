#!/usr/bin/env bash
# تشغيل البوت على Termux (بوايك لوك عشان أندرويد ما يقفلهوش)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [ -x "$DIR/.venv/bin/python" ]; then
    PY="$DIR/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PY="python3"
elif command -v python >/dev/null 2>&1; then
    PY="python"
else
    printf 'مفيش بايثون. شغّل: bash %s/install-termux.sh\n' "$DIR"
    exit 1
fi

if ! grep -qE '^BOT_TOKEN=.+' "$DIR/config.env" 2>/dev/null; then
    printf '\nمفيش توكن في config.env.\nالصقه بأمر:  bash %s/set-token.sh\n\n' "$DIR"
    exit 1
fi

if ! grep -qE '^OWNER_ID=[0-9]+' "$DIR/config.env" 2>/dev/null; then
    printf '\n⚠️  مفيش OWNER_ID في config.env — البوت هيرفض أي حد لحد ما تحطه.\n'
    printf '    ابعت /id للبوت، وبعدين:  bash %s/set-owner.sh\n\n' "$DIR"
fi

if command -v termux-wake-lock >/dev/null 2>&1; then
    termux-wake-lock 2>/dev/null || true
    trap 'termux-wake-unlock 2>/dev/null || true' EXIT INT TERM
fi

printf '\nالبوت شغّال. سيب Termux مفتوح في الخلفية. Ctrl+C للإيقاف.\n\n'
exec "$PY" -m bot
