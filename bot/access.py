"""Who is allowed to use this bot.

The first person who sends /start becomes the owner and is written to a small
JSON file next to the bot, so the bot stays private even though its username is
public. Extra people can be added through ALLOWED_USERS in config.env.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path

log = logging.getLogger(__name__)


class Access:
    def __init__(self, path: Path, extra_users: list[int] | None = None):
        self.path = Path(path)
        self.extra_users = list(extra_users or [])
        self._lock = threading.Lock()

    # ---------- storage ----------

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"owner": None, "allowed": []}
        except (OSError, ValueError):
            log.warning("ملف المالك مش مقروء: %s", self.path)
            return {"owner": None, "allowed": []}
        if not isinstance(data, dict):
            return {"owner": None, "allowed": []}
        data.setdefault("owner", None)
        data.setdefault("allowed", [])
        return data

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    # ---------- api ----------

    @property
    def owner(self) -> int | None:
        owner = self._read().get("owner")
        return int(owner) if owner else None

    def allowed(self) -> list[int]:
        data = self._read()
        users = {int(x) for x in data.get("allowed", []) if str(x).strip()}
        users.update(self.extra_users)
        return sorted(users)

    def claim(self, user_id: int) -> bool:
        """Make user_id the owner if there is none yet. True when it just did."""
        with self._lock:
            data = self._read()
            if data.get("owner"):
                return False
            data["owner"] = int(user_id)
            self._write(data)
            log.info("المالك اتسجل: %s", user_id)
            return True

    def can_use(self, user_id: int) -> bool:
        """True when this user may use the bot.

        Before anyone claims the bot it stays open, so the owner can claim it
        with the very first /start.
        """
        owner = self.owner
        if owner is None:
            return True
        return user_id == owner or user_id in self.allowed()

    def add(self, user_id: int) -> bool:
        with self._lock:
            data = self._read()
            users = {int(x) for x in data.get("allowed", [])}
            if int(user_id) in users:
                return False
            users.add(int(user_id))
            data["allowed"] = sorted(users)
            self._write(data)
            return True

    def remove(self, user_id: int) -> bool:
        with self._lock:
            data = self._read()
            users = {int(x) for x in data.get("allowed", [])}
            if int(user_id) not in users:
                return False
            users.discard(int(user_id))
            data["allowed"] = sorted(users)
            self._write(data)
            return True
