"""Every agent has one job, writes one state file, and leaves a heartbeat. Errors never crash the desk."""

from __future__ import annotations

import time
import traceback
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..desk import Desk


class Agent:
    name = "agent"  # short id used on the CLI: gbt tick <name>
    title = "Agent"  # job title shown in reports
    mission = ""  # one line: what this agent is responsible for
    never = ""  # the one thing this agent is never allowed to do

    def __init__(self, desk: Desk):
        self.desk = desk
        self.board = desk.board

    def _event(self, agent: str, kind: str, message: str, **data: Any) -> None:
        self.board.event(agent, kind, message, at=self.desk.now(), **data)

    def run(self) -> dict[str, Any]:  # pragma: no cover - implemented by each agent
        raise NotImplementedError

    def __call__(self) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            out = self.run()
            status = "ok"
            summary = out.get("summary", "done")
        except Exception as e:  # noqa: BLE001 - one agent failing must never stop the others
            out = {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc(limit=4)}
            status, summary = "error", out["error"]
            self.board.event(self.name, "error", summary, at=self.desk.now())
        self.board.heartbeat(self.name, status, summary, time.perf_counter() - t0, at=self.desk.now())
        self.desk.log(self, status, summary)
        out["status"] = status
        return out
