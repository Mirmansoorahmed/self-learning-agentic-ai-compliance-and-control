"""Release controller: SoD, shadow, canary, enforce, rollback, kill switch."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..config import Config, load_config
from ..ledger import Ledger, LedgerError

# Humans who may stop a canary; any one is sufficient.
STOP_AUTHORITIES = {"human:ops-lead", "human:risk", "human:aco"}

# Compensating actions for effects that may already have left the system.
COMPENSATING_ACTIONS = [
    "send a correction for any claim-status email sent during canary",
    "reopen any ticket opened during canary",
    "flag any pre-filled form a human already used",
]


class ReleaseError(Exception):
    pass


class SoDError(ReleaseError):
    pass


@dataclass
class ReleaseState:
    candidate_digest: str
    stage: str = "none"  # none|shadow|canary|enforced|rolled_back|stopped
    served_digest: str | None = None  # the digest currently enforced for all
    previous_digest: str | None = None
    notes: list[str] = field(default_factory=list)


@dataclass
class ReleaseController:
    cfg: Config = field(default_factory=load_config)
    ledger: Ledger | None = None

    # -- separation of duties -------------------------------------------------
    @staticmethod
    def check_sod(proposer: str, approver: str, promoter: str, plan_author: str) -> None:
        if len({proposer, approver, promoter}) < 3:
            raise SoDError("proposer, approver and promoter must all differ")
        if plan_author == approver:
            raise SoDError("plan author must not be the release approver")

    def _log(self, actor: str, rtype: str, payload: dict) -> None:
        if self.ledger is None:
            return
        try:
            self.ledger.append_payload(actor, rtype, payload)
        except LedgerError as exc:  # fail closed
            raise ReleaseError(f"ledger write failed; release held: {exc}") from exc

    # -- shadow ---------------------------------------------------------------
    def shadow(self, state: ReleaseState) -> ReleaseState:
        state.stage = "shadow"
        # Shadow runs alongside; answers are NOT served.
        state.served_digest = state.served_digest  # unchanged
        self._log("svc:release", "shadow", {"candidate": state.candidate_digest, "served": False})
        return state

    # -- canary ---------------------------------------------------------------
    def canary(
        self,
        state: ReleaseState,
        breach: bool = False,
        share: float = 0.05,
    ) -> ReleaseState:
        state.stage = "canary"
        self._log("svc:release", "canary_start",
                  {"candidate": state.candidate_digest, "share": share})
        if breach:
            # Pre-registered stop rule fires -> auto-stop + one-step rollback.
            return self.stop_and_rollback(state, by="rule:drift_breach")
        self._log("svc:release", "canary_pass", {"candidate": state.candidate_digest})
        return state

    def stop_canary(self, state: ReleaseState, by: str) -> ReleaseState:
        if by not in STOP_AUTHORITIES and not by.startswith("rule:"):
            # Proposer/promoter cannot override a stop; only named authorities or
            # the pre-registered rule may stop.
            raise ReleaseError(f"{by!r} is not authorised to stop the canary")
        return self.stop_and_rollback(state, by=by)

    def stop_and_rollback(self, state: ReleaseState, by: str) -> ReleaseState:
        state.stage = "stopped"
        rolled = self.rollback(state)
        rolled.notes.append(f"canary stopped by {by}; compensating actions required")
        self._log("svc:release", "canary_stop",
                  {"by": by, "compensating_actions": COMPENSATING_ACTIONS,
                   "rolled_back_to": rolled.served_digest})
        return rolled

    # -- enforce / rollback ---------------------------------------------------
    def enforce(self, state: ReleaseState) -> ReleaseState:
        if state.stage not in ("canary", "shadow"):
            raise ReleaseError("cannot enforce before a clean shadow/canary")
        state.previous_digest = state.served_digest
        state.served_digest = state.candidate_digest
        state.stage = "enforced"
        self._log("svc:release", "enforce",
                  {"served": state.served_digest, "previous": state.previous_digest})
        return state

    def rollback(self, state: ReleaseState) -> ReleaseState:
        # One step: re-pin the previous served digest. If nothing was enforced
        # yet (stopped during shadow/canary), the incumbent is still serving, so
        # keep it.
        prev = state.previous_digest if state.previous_digest is not None else state.served_digest
        state.served_digest = prev
        state.stage = "rolled_back"
        self._log("svc:release", "rollback", {"served": prev})
        return state

    def restart_requires_new_approval(self, state: ReleaseState) -> bool:
        return state.stage in ("stopped", "rolled_back")

    # -- kill switch ----------------------------------------------------------
    def kill_switch(self, digest: str) -> list[str]:
        """Deny a digest at the GATEWAY first, then the other enforcement points."""
        order = ["gateway", "clients"]
        applied: list[str] = []
        for point in order:
            d = self.cfg.publish_dir / point
            d.mkdir(parents=True, exist_ok=True)
            pins_path = d / "pins.lock.json"
            pins = (
                json.loads(pins_path.read_text(encoding="utf-8"))
                if pins_path.exists()
                else {"pins": {}, "denylist": []}
            )
            denylist = set(pins.get("denylist", []))
            denylist.add(digest)
            pins["denylist"] = sorted(denylist)
            pins_path.write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")
            applied.append(point)
        self._log("svc:release", "kill_switch", {"digest": digest, "order": applied})
        return applied


__all__ = [
    "ReleaseController",
    "ReleaseState",
    "ReleaseError",
    "SoDError",
    "STOP_AUTHORITIES",
    "COMPENSATING_ACTIONS",
]
