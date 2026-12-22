from pathlib import Path
import time
import urllib.request

import yt_dlp

from bot.config import Config
from bot.downloader import _base_opts, resolve_ffmpeg

cfg = Config(bot_token="1:x")
opts = _base_opts(cfg, Path("/tmp"), resolve_ffmpeg(cfg))
opts["skip_download"] = True
with yt_dlp.YoutubeDL(opts) as y:
    info = y.extract_info("https://www.instagram.com/reel/CDUMkliABpa/", download=False)

for f in info.get("formats", []):
    if f.get("height") in (1280, 896) and f.get("vcodec") not in (None, "none"):
        url = f["url"]
        t0 = time.time()
        try:
            req = urllib.request.Request(url, method="HEAD")
            with urllib.request.urlopen(req, timeout=8) as r:
                print(f.get("height"), "status", r.status,
                      "len", r.headers.get("Content-Length"), f"{time.time()-t0:.2f}s")
        except Exception as exc:
            print(f.get("height"), "ERR", type(exc).__name__, str(exc)[:100])
