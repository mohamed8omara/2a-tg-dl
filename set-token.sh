#!/usr/bin/env bash
# حفظ توكن البوت في config.env (بدون ما تحتاج محرر نصوص)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$DIR/config.env"

if [ ! -f "$CONFIG" ]; then
    cp "$DIR/config.example.env" "$CONFIG"
fi

printf '\nافتح تلجرام ← @BotFather ← /newbot ← هيبعتلك توكن.\n'
printf 'الصق التوكن هنا وبعدين Enter:\n\n> '

IFS= read -r TOKEN || true
TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"

if [ -z "$TOKEN" ]; then
    printf '\nمفيش توكن. مفيش حاجة اتغيرت.\n'
    exit 1
fi

case "$TOKEN" in
    *[!A-Za-z0-9:_-]*)
        printf '\nالتوكن فيه حروف غريبة. التوكن الصح شكله: 1234567890:AAE...\n'
        printf 'مفيش حاجة اتغيرت.\n'
        exit 1
        ;;
esac

if ! printf '%s' "$TOKEN" | grep -qE '^[0-9]{6,}:[A-Za-z0-9_-]{30,}$'; then
    printf '\nشكل التوكن مش مظبوط. لازم يبدأ بأرقام وبعدين : وبعدين حروف طويلة.\n'
    printf 'اللي اتكتب: %s\n' "$(printf '%s' "$TOKEN" | cut -c1-12)…"
    printf 'مفيش حاجة اتغيرت.\n'
    exit 1
fi

TMP="$(mktemp)"
awk -v token="$TOKEN" '
    /^BOT_TOKEN=/ { print "BOT_TOKEN=" token; done = 1; next }
    { print }
    END { if (!done) print "BOT_TOKEN=" token }
' "$CONFIG" > "$TMP"
mv "$TMP" "$CONFIG"
chmod 600 "$CONFIG"

printf '\n✓ التوكن اتحفظ في %s\n' "$CONFIG"
printf 'شغّل البوت دلوقتي بـ:  bash %s/run-termux.sh\n\n' "$DIR"
