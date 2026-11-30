"""24/7 supervisor: every agent runs on its own schedule, in parallel threads, on Grok Bot's cloud computer.

Scout (hourly), the night shift (Researcher then Validator), the trade loop (Portfolio -> Risk -> Execution
every 15 minutes) and the Chief's briefs all run at the same time. A long research run never blocks trading.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .desk import Desk
from .state import iso


@dataclass
class Job:
    name: str
    fn: Callable[[], object]
    every_min: float | None = None  # interval jobs
    at: list[str] = field(default_factory=list)  # daily "HH:MM" jobs
    tz: str = "UTC"
    last_run: datetime | None = None
    last_slot: str | None = None

    def due(self, now: datetime) -> bool:
        if self.every_min is not None:
            return self.last_run is None or now - self.last_run >= timedelta(minutes=self.every_min)
        local = now.astimezone(ZoneInfo(self.tz))
        for hhmm in self.at:
            h, m = (int(x) for x in hhmm.split(":"))
            slot = f"{local:%Y-%m-%d} {hhmm}"
            if (
                (local.hour, local.minute) >= (h, m)
                and self.last_slot != slot
                and local.hour * 60 + local.minute - (h * 60 + m) < 60
            ):
                return True
        return False

    def mark(self, now: datetime) -> None:
        self.last_run = now
        local = now.astimezone(ZoneInfo(self.tz))
        passed = [t for t in self.at if (local.hour, local.minute) >= tuple(int(x) for x in t.split(":"))]
        if passed:
            self.last_slot = f"{local:%Y-%m-%d} {max(passed)}"


def build_jobs(desk: Desk) -> list[Job]:
    sc = desk.settings.schedule
    research_done = desk.board.read("research") is not None

    def night():
        desk.tick("research")
        desk.tick("validate")

    jobs = [
        Job("scout", lambda: desk.tick("scout"), every_min=sc.scout_every_min),
        Job("night_shift", night, at=[sc.research_at_utc], tz="UTC"),
        Job("validate", lambda: desk.tick("validate"), every_min=sc.validate_every_min),
        Job("trade", lambda: desk.tick("trade"), every_min=sc.trade_every_min),
        Job("chief", lambda: desk.tick("chief"), at=list(sc.brief_at), tz=sc.timezone),
    ]
    if not research_done:  # first start: research right away instead of waiting for tonight
        jobs.append(Job("first_hunt", night, every_min=10**9))
    else:
        jobs[2].last_run = datetime.now(timezone.utc)  # validator already has fresh results
    return jobs


def run_forever(desk: Desk, stop: threading.Event | None = None, poll_s: float = 5.0) -> None:
    stop = stop or threading.Event()
    jobs = build_jobs(desk)
    running: dict[str, Future] = {}
    pid_file = desk.board.state_dir / "desk.pid"
    pid_file.write_text(str(os.getpid()))
    desk.board.event("supervisor", "start", f"desk started with {len(jobs)} schedules (pid {os.getpid()})")
    with ThreadPoolExecutor(max_workers=6, thread_name_prefix="agent") as pool:
        try:
            while not stop.is_set():
                now = datetime.now(timezone.utc)
                for job in jobs:
                    busy = job.name in running and not running[job.name].done()
                    if not busy and job.due(now):
                        job.mark(now)
                        running[job.name] = pool.submit(job.fn)
                desk.board.write(
                    "supervisor",
                    {
                        "at": iso(now),
                        "pid": os.getpid(),
                        "jobs": {
                            j.name: {
                                "last_run": iso(j.last_run) if j.last_run else None,
                                "running": j.name in running and not running[j.name].done(),
                            }
                            for j in jobs
                        },
                    },
                )
                stop.wait(poll_s)
        finally:
            desk.board.event("supervisor", "stop", "desk stopped")
            if pid_file.exists():
                pid_file.unlink()
            time.sleep(0)
