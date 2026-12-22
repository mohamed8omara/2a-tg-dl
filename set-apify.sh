#!/usr/bin/env bash
# حفظ توكن Apify في config.env، أو شيله (سيبه فاضي وEnter)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$DIR/config.env"

if [ ! -f "$CONFIG" ]; then
    cp "$DIR/config.example.env" "$CONFIG"
fi

printf '\nتوكن Apify بيجي من: apify.com ← Settings ← API & Integrations\n'
printf 'الصق التوكن هنا وبعدين Enter (أو سيبه فاضي وEnter عشان تشيله):\n\n> '

IFS= read -r TOKEN || true
TOKEN="$(printf '%s' "$TOKEN" | tr -d '[:space:]')"

TMP="$(mktemp)"
if [ -z "$TOKEN" ]; then
    awk '
        /^APIFY_TOKEN=/ { print "APIFY_TOKEN="; done = 1; next }
        { print }
        END { if (!done) print "APIFY_TOKEN=" }
    ' "$CONFIG" > "$TMP"
    mv "$TMP" "$CONFIG"
    chmod 600 "$CONFIG"
    printf '\n✓ توكن Apify اتشال. البوت مش هيستدعي Apify خالص.\n\n'
    exit 0
fi

case "$TOKEN" in
    apify_api_*) ;;
    *)
        printf '\nالتوكن لازم يبدأ بـ apify_api_  — اللي اتكتب: %s…\n' "$(printf '%s' "$TOKEN" | cut -c1-12)"
        printf 'مفيش حاجة اتغيرت.\n\n'
        exit 1
        ;;
esac

awk -v token="$TOKEN" '
    /^APIFY_TOKEN=/ { print "APIFY_TOKEN=" token; done = 1; next }
    { print }
    END { if (!done) print "APIFY_TOKEN=" token }
' "$CONFIG" > "$TMP"
mv "$TMP" "$CONFIG"
chmod 600 "$CONFIG"

printf '\n✓ توكن Apify اتحفظ.\n'
printf 'أعد تشغيل البوت عشان يقراه:  bash %s/stop.sh && bash %s/run-termux.sh\n\n' "$DIR" "$DIR"
