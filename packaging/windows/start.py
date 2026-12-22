"""نقطة تشغيل نسخة ويندوز الجاهزة: تتأكد من التوكن، تفحص الأدوات، وتشغّل البوت."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.env"
PYTHON = ROOT / "python" / "python.exe"

WELCOME = "=" * 50

MISSING_TOKEN = """
محتاج التوكن الأول، خطوتين بس:

١. افتح تلجرام، ابعت /newbot لـ @BotFather، هيديك توكن شكله:
   1234567890:AAExampleTokenFromBotFather
٢. الصق التوكن في الملف اللي هيفتحلك دلوقتي (config.env) بعد BOT_TOKEN=
   واحفظ الملف (Ctrl+S) واقفل المفكرة، وبعدين شغّل START-HERE.bat تاني.
"""

NO_PYTHON = """
مفيش python.exe جوه فولدر python.
الملف المضغوط غالبًا اتفك ناقص. فك ضغط الزيب تاني كامل (Extract All) وشغّل START-HERE.bat.
"""


def read_token() -> str:
    if not CONFIG.is_file():
        CONFIG.write_text(
            "# حط التوكن بعد BOT_TOKEN=\nBOT_TOKEN=\n", encoding="utf-8"
        )
        return ""
    for line in CONFIG.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("BOT_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def run(args: list[str]) -> int:
    return subprocess.call(args, cwd=str(ROOT))


def main() -> int:
    print(WELCOME)
    print("   2A DL Bot - بوت تنزيل الفيديوهات")
    print(WELCOME)
    print()

    if not PYTHON.is_file():
        print(NO_PYTHON)
        return 1

    token = read_token()
    if not token:
        print(MISSING_TOKEN)
        try:
            subprocess.run(["notepad.exe", str(CONFIG)], check=False)
        except OSError:
            pass
        return 1

    print("بفحص الإعدادات…")
    print()
    code = run([str(PYTHON), "-m", "bot", "--check"])
    if code != 0:
        print()
        print("في مشكلة في الإعدادات. صلّحها في config.env وبعدين شغّل START-HERE.bat تاني.")
        return 1

    print()
    print("البوت شغّال دلوقتي. سيب الشباك ده مفتوح.")
    print("تقفله بـ Ctrl+C أو بقفل الشباك.")
    print()
    try:
        return run([str(PYTHON), "-m", "bot"])
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
