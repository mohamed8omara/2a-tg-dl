#!/usr/bin/env python3
"""Build the one-click Windows package.

Downloads the official embeddable Python for Windows, drops in the bot's
dependencies as wheels (no pip needed on the target machine), copies the bot
code and the launcher files from packaging/windows/, and zips the result.

Run it from the repo root, on any OS with internet:

    python tools/build_windows_package.py --out dist/2A-DL-Bot-Windows.zip

The package ships Python, python-telegram-bot, yt-dlp and ffmpeg (through
imageio-ffmpeg), so the user only extracts the zip and double clicks
START-HERE.bat. No token is ever included.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

PYTHON_VERSION = "3.13.7"
PYTHON_ZIP = f"python-{PYTHON_VERSION}-embed-amd64.zip"
PYTHON_URL = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/{PYTHON_ZIP}"
WHEEL_TAG = {"python": "313", "platform": "win_amd64", "abi": "cp313"}
PACKAGE_NAME = "2A-DL-Bot"

REPO = Path(__file__).resolve().parent.parent
LAUNCHER_DIR = REPO / "packaging" / "windows"
REQUIREMENTS = REPO / "requirements.txt"

PTH_CONTENT = """python313.zip
.
Lib\\site-packages
..
import site
"""


def download(url: str, target: Path) -> Path:
    print(f"↓ {url}")
    with urllib.request.urlopen(url, timeout=180) as response, target.open("wb") as handle:
        shutil.copyfileobj(response, handle)
    return target


def fetch_wheels(wheels_dir: Path) -> None:
    wheels_dir.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "pip",
        "download",
        "--only-binary=:all:",
        "--platform",
        WHEEL_TAG["platform"],
        "--python-version",
        WHEEL_TAG["python"],
        "--implementation",
        "cp",
        "--abi",
        WHEEL_TAG["abi"],
        "-d",
        str(wheels_dir),
        "-r",
        str(REQUIREMENTS),
    ]
    print("↓ wheels for", WHEEL_TAG)
    subprocess.run(command, check=True)


def stage(stage_dir: Path, wheels_dir: Path, python_zip: Path) -> None:
    root = stage_dir / PACKAGE_NAME
    python_dir = root / "python"
    site_packages = python_dir / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(python_zip) as archive:
        archive.extractall(python_dir)

    (python_dir / "python313._pth").write_text(PTH_CONTENT, encoding="ascii")

    for wheel in sorted(wheels_dir.glob("*.whl")):
        with zipfile.ZipFile(wheel) as archive:
            archive.extractall(site_packages)

    shutil.copytree(
        REPO / "bot",
        root / "bot",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    for name in ("LICENSE",):
        shutil.copy2(REPO / name, root / name)
    for item in LAUNCHER_DIR.iterdir():
        shutil.copy2(item, root / item.name)


def verify(root: Path) -> None:
    """Fail the build if anything essential is missing."""
    checks = {
        "python": root / "python" / "python.exe",
        "pth": root / "python" / "python313._pth",
        "telegram": root / "python" / "Lib" / "site-packages" / "telegram",
        "yt_dlp": root / "python" / "Lib" / "site-packages" / "yt_dlp",
        "ffmpeg": None,
        "bot": root / "bot" / "main.py",
        "launcher": root / "START-HERE.bat",
        "config": root / "config.env",
    }
    binaries = list(
        (root / "python" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries").glob(
            "ffmpeg-win-*.exe"
        )
    )
    checks["ffmpeg"] = binaries[0] if binaries else None

    missing = [name for name, path in checks.items() if path is None or not Path(path).exists()]
    if missing:
        raise SystemExit(f"الحزمة ناقصة: {', '.join(missing)}")

    token_line = [
        line
        for line in (root / "config.env").read_text(encoding="utf-8").splitlines()
        if line.strip().startswith("BOT_TOKEN=")
    ]
    if not token_line or token_line[0].split("=", 1)[1].strip():
        raise SystemExit("config.env لازم يكون فيه BOT_TOKEN= فاضي (من غير توكن)")

    print(f"✓ الحزمة سليمة ({len(binaries)} ffmpeg)")


def zip_dir(root: Path, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(root.parent))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="dist/2A-DL-Bot-Windows.zip")
    parser.add_argument("--keep", action="store_true", help="احتفظ بالمجلد المؤقت")
    args = parser.parse_args()

    out = Path(args.out).resolve()
    work = Path(tempfile.mkdtemp(prefix="2a-dl-win-"))
    try:
        python_zip = download(PYTHON_URL, work / PYTHON_ZIP)
        wheels = work / "wheels"
        fetch_wheels(wheels)
        stage(work / "stage", wheels, python_zip)
        root = work / "stage" / PACKAGE_NAME
        verify(root)
        archive = zip_dir(root, out)
        size_mb = archive.stat().st_size / (1024 * 1024)
        print(f"✓ {archive} ({size_mb:.1f} MB)")
    finally:
        if args.keep:
            print(f"مجلد العمل: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
