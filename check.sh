#!/usr/bin/env bash
# فحص سريع: الإعدادات، المالك الحالي، النسخ، وحد Apify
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

exec "$PY" -m bot --check "$@"
