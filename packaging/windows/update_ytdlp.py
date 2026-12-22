import io
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "python" / "Lib" / "site-packages"
PYTHON = ROOT / "python" / "python.exe"
API = "https://pypi.org/pypi/yt-dlp/json"


def latest_wheel() -> tuple[str, str]:
    with urllib.request.urlopen(API, timeout=60) as response:
        data = json.load(response)
    version = data["info"]["version"]
    for item in data.get("urls", []):
        if item.get("packagetype") == "bdist_wheel" and item["filename"].endswith(".whl"):
            return version, item["url"]
    raise RuntimeError("مفيش ملف wheel في آخر نسخة")


def main() -> int:
    print("بدور على آخر نسخة من yt-dlp…")
    try:
        version, url = latest_wheel()
    except Exception as exc:  # noqa: BLE001
        print("مش قادر أوصل لـ PyPI. اتأكد من الإنترنت:", exc)
        return 1

    print(f"آخر نسخة: {version}")
    try:
        blob = urllib.request.urlopen(url, timeout=180).read()
    except Exception as exc:  # noqa: BLE001
        print("التنزيل فشل:", exc)
        return 1

    for old in SITE.glob("yt_dlp*"):
        if old.is_dir():
            shutil.rmtree(old, ignore_errors=True)
        else:
            old.unlink(missing_ok=True)

    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        archive.extractall(SITE)

    print("بتأكد إن النسخة الجديدة بتشتغل…")
    code = subprocess.call(
        [str(PYTHON), "-c", "import yt_dlp; print('yt-dlp', yt_dlp.version.__version__)"],
        cwd=str(ROOT),
    )
    print("تم التحديث ✅" if code == 0 else "حصلت مشكلة في التحديث")
    return code


if __name__ == "__main__":
    sys.exit(main())
