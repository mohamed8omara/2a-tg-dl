#!/usr/bin/env bash
# وقف البوت اللي شغّال في الخلفية (من غير ما تدوّر على الشباك)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PIDFILE="$DIR/data/bot.pid"

if [ ! -f "$PIDFILE" ]; then
    printf '\nالبوت مش شغّال (مفيش ملف PID).\n\n'
    exit 0
fi

PID="$(tr -cd '0-9' < "$PIDFILE")"

# العملية بتفضل موجودة في /proc وهي "زومبي" بعد ما تموت، فبنشوف حالتها كمان
alive() {
    [ -d "/proc/$1" ] || return 1
    state="$(sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | cut -d' ' -f1)"
    [ "$state" = "Z" ] && return 1
    return 0
}

if [ -z "$PID" ] || ! alive "$PID"; then
    rm -f "$PIDFILE"
    printf '\nالبوت مش شغّال (العملية خلصت قبل كده).\n\n'
    exit 0
fi

kill "$PID" 2>/dev/null || true

for _ in 1 2 3 4 5 6 7 8 9 10; do
    alive "$PID" || break
    sleep 0.5
done

if alive "$PID"; then
    kill -9 "$PID" 2>/dev/null || true
    printf '\n⚠️  البوت اتقفل بالقوة (كان معلّق).\n\n'
else
    printf '\n✓ البوت وقف.\n\n'
fi

rm -f "$PIDFILE"
