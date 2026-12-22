#!/usr/bin/env bash
# تشغيل/قفل الحفظ على الموبايل (SAVE_LOCAL)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$DIR/config.env"
DEFAULT_DIR="/sdcard/Download/2A-DL"

if [ ! -f "$CONFIG" ]; then
    cp "$DIR/config.example.env" "$CONFIG"
fi

set_value() {
    key="$1"
    value="$2"
    tmp="$(mktemp)"
    awk -v k="$key" -v v="$value" '
        $0 ~ "^" k "=" { print k "=" v; done = 1; next }
        { print }
        END { if (!done) print k "=" v }
    ' "$CONFIG" > "$tmp"
    mv "$tmp" "$CONFIG"
    chmod 600 "$CONFIG"
}

mode="${1:-}"
if [ -z "$mode" ]; then
    printf '\nالبوت دلوقتي: '
    if grep -qE '^SAVE_LOCAL=(1|true|yes|on)' "$CONFIG"; then
        printf 'بيحفظ على الموبايل\n'
    else
        printf 'بيرفع على تلجرام\n'
    fi
    printf '\n١) الحفظ على الموبايل (مش هيرفع على تلجرام)\n'
    printf '٢) الرفع على تلجرام زي العادي\n\n'
    printf 'اكتب 1 أو 2 وبعدين Enter:\n\n> '
    IFS= read -r answer || true
    case "$answer" in
        1) mode="on" ;;
        2) mode="off" ;;
        *) printf '\nمفيش تغيير.\n\n'; exit 1 ;;
    esac
fi

case "$mode" in
    on|1|1on|enable)
        set_value SAVE_LOCAL 1
        if ! grep -qE '^SAVE_DIR=.+' "$CONFIG"; then
            set_value SAVE_DIR "$DEFAULT_DIR"
        fi
        save_dir="$(grep -E '^SAVE_DIR=' "$CONFIG" | head -1 | cut -d= -f2-)"
        printf '\n✓ الحفظ على الموبايل اتفعّل.\n'
        printf 'المجلد: %s\n' "${save_dir:-$DEFAULT_DIR}"
        if [ ! -d /sdcard/Download ] || [ ! -w /sdcard/Download ]; then
            printf '\n⚠️  صلاحية التخزين مش متفعّلة. شغّل الأمر ده مرة واحدة ووافق على السماح:\n'
            printf '    termux-setup-storage\n'
        fi
        ;;
    off|0|disable)
        set_value SAVE_LOCAL 0
        printf '\n✓ رجع يرفع على تلجرام زي الأول.\n'
        ;;
    *)
        printf '\nاستخدم: bash %s/set-save.sh on    (أو off)\n\n' "$DIR"
        exit 1
        ;;
esac

printf '\nأعد تشغيل البوت عشان يقرأ الإعداد:  bash %s/stop.sh && bash %s/run-termux.sh\n\n' "$DIR" "$DIR"
