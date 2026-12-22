#!/usr/bin/env bash
# حفظ رقم المالك (OWNER_ID) في config.env بدون محرر نصوص
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$DIR/config.env"

if [ ! -f "$CONFIG" ]; then
    cp "$DIR/config.example.env" "$CONFIG"
fi

printf '\nرقمك على تلجرام تجيبه من البوت نفسه: ابعت /id وهو هيرد عليك برقمك.\n'
printf 'حط الرقم هنا وبعدين Enter:\n\n> '

IFS= read -r OWNER || true
OWNER="$(printf '%s' "$OWNER" | tr -cd '0-9')"

if [ -z "$OWNER" ]; then
    printf '\nمفيش رقم. مفيش حاجة اتغيرت.\n'
    exit 1
fi

if [ "${#OWNER}" -lt 5 ]; then
    printf '\nالرقم قصير أوي. أرقام تلجرام ٩ أو ١٠ أرقام عادةً.\n'
    printf 'مفيش حاجة اتغيرت.\n'
    exit 1
fi

TMP="$(mktemp)"
awk -v owner="$OWNER" '
    /^OWNER_ID=/ { print "OWNER_ID=" owner; done = 1; next }
    { print }
    END { if (!done) print "OWNER_ID=" owner }
' "$CONFIG" > "$TMP"
mv "$TMP" "$CONFIG"
chmod 600 "$CONFIG"

printf '\n✓ المالك اتسجّل: %s\n' "$OWNER"
printf 'شغّل البوت بـ:  bash %s/run-termux.sh\n\n' "$DIR"
