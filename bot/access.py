"""Who is allowed to use this bot.

The owner is exactly ``OWNER_ID`` from config.env. Nothing else can make
somebody the owner, and no message from a stranger can.

If ``OWNER_ID`` is missing the bot **fails closed**: it answers nobody and
tells the operator to set ``OWNER_ID``. That way a freshly deployed bot with a
public username can never be claimed by whoever finds it first.

``data/owner.json`` is still used, but only for the extra users the owner
allows (``/adduser``); a legacy ``owner`` key in it is ignored.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path

log = logging.getLogger(__name__)


class Access:
    def __init__(
        self,
        path: Path,
        extra_users: list[int] | None = None,
        owner_id: int | None = None,
    ):
        self.path = Path(path)
        self.extra_users = list(extra_users or [])
        self.fixed_owner = int(owner_id) if owner_id else None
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
        return self.fixed_owner

    @property
    def configured(self) -> bool:
        """False when nobody is the owner yet: the bot refuses everyone."""
        return self.owner is not None

    def allowed(self) -> list[int]:
        data = self._read()
        users = {int(x) for x in data.get("allowed", []) if str(x).strip()}
        users.update(self.extra_users)
        return sorted(users)

    def can_use(self, user_id: int) -> bool:
        owner = self.owner
        if owner is None:
            return False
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
