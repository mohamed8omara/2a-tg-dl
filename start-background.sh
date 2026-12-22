#!/usr/bin/env bash
# تشغيل البوت في الخلفية جوه tmux، يفضل شغّال بعد ما تقفل Termux
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v tmux >/dev/null 2>&1; then
    printf '\nمفيش tmux. ثبّته: pkg install tmux\n\n'
    exit 1
fi

if tmux has-session -t bot 2>/dev/null; then
    printf '\nالبوت شغّال خلاص في الخلفية.\n'
    printf 'تشوف اللي بيحصل: tmux attach -t bot\n\n'
    exit 0
fi

tmux new-session -d -s bot "cd '$DIR' && bash '$DIR/run-termux.sh'"

sleep 2
if tmux has-session -t bot 2>/dev/null; then
    printf '\n✓ البوت شغّال في الخلفية (جلسة tmux اسمها bot).\n\n'
    printf 'تشوف اللوج لحظة بلحظة:  tmux attach -t bot   (تخرج منه بـ Ctrl+B وبعدين D)\n'
    printf 'تقفله:                  bash %s/stop.sh\n\n' "$DIR"
else
    printf '\n✗ الجلسة قفلت فورًا. شوف السبب:\n\n'
    printf '  bash %s/run-termux.sh\n\n' "$DIR"
    exit 1
fi
