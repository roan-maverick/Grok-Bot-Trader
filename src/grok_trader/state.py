"""The shared blackboard every agent reads and writes.

Plain JSON files in one folder, written atomically, so Grok Bot (or you) can open any of them and see
exactly what each agent decided and why. The trade journal is an append-only CSV.
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

JOURNAL_FIELDS = ["time", "symbol", "side", "qty", "price", "notional", "fee", "slippage_bps", "reason", "broker"]
_lock = threading.RLock()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None = None) -> str:
    return (dt or now_utc()).isoformat(timespec="seconds")


class Blackboard:
    def __init__(self, home: str | Path):
        self.home = Path(home)
        self.state_dir = self.home / "state"
        self.reports_dir = self.home / "reports"
        self.logs_dir = self.home / "logs"
        for d in (self.state_dir, self.reports_dir, self.logs_dir):
            d.mkdir(parents=True, exist_ok=True)

    # ---------- JSON documents ----------
    def path(self, name: str) -> Path:
        return self.state_dir / f"{name}.json"

    def read(self, name: str, default: Any = None) -> Any:
        p = self.path(name)
        with _lock:
            if not p.exists():
                return default
            try:
                return json.loads(p.read_text())
            except json.JSONDecodeError:
                return default

    def write(self, name: str, data: Any) -> Path:
        p = self.path(name)
        with _lock:
            fd, tmp = tempfile.mkstemp(dir=self.state_dir, prefix=f".{name}.", suffix=".tmp")
            with os.fdopen(fd, "w") as f:
                json.dump(data, f, indent=2, default=str)
            os.replace(tmp, p)
        return p

    # ---------- heartbeats + events ----------
    def heartbeat(self, agent: str, status: str, summary: str, seconds: float, at: datetime | None = None) -> None:
        with _lock:
            beats = self.read("heartbeats", {}) or {}
            beats[agent] = {"at": iso(at), "status": status, "summary": summary, "seconds": round(seconds, 2)}
            self.write("heartbeats", beats)

    def event(self, agent: str, kind: str, message: str, at: datetime | None = None, **data: Any) -> None:
        line = json.dumps({"at": iso(at), "agent": agent, "kind": kind, "message": message, **data}, default=str)
        with _lock, open(self.logs_dir / "events.jsonl", "a") as f:
            f.write(line + "\n")

    def events(self, limit: int = 50) -> list[dict]:
        p = self.logs_dir / "events.jsonl"
        if not p.exists():
            return []
        lines = p.read_text().splitlines()[-limit:]
        return [json.loads(x) for x in lines if x.strip()]

    # ---------- journal ----------
    @property
    def journal_path(self) -> Path:
        return self.home / "journal.csv"

    def journal(self, row: dict) -> None:
        with _lock:
            new = not self.journal_path.exists()
            with open(self.journal_path, "a", newline="") as f:
                w = csv.DictWriter(f, fieldnames=JOURNAL_FIELDS, extrasaction="ignore")
                if new:
                    w.writeheader()
                w.writerow(row)

    def journal_rows(self) -> list[dict]:
        if not self.journal_path.exists():
            return []
        with open(self.journal_path, newline="") as f:
            return list(csv.DictReader(f))

    # ---------- kill switch ----------
    @property
    def kill_path(self) -> Path:
        return self.state_dir / "KILL"

    def killed(self) -> str | None:
        if not self.kill_path.exists():
            return None
        return self.kill_path.read_text().strip() or "kill switch engaged"

    def kill(self, reason: str) -> None:
        self.kill_path.write_text(f"{iso()} {reason}")

    def resume(self) -> None:
        if self.kill_path.exists():
            self.kill_path.unlink()
