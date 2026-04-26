import time

from .enums import SessionState
from .models import SessionConfig


class SecurityStateMachine:
    def __init__(self, config: SessionConfig) -> None:
        self._config = config
        self._state = SessionState.BASELINE
        self._elevated_at: float | None = None
        self._bootstrap_state()

    def _bootstrap_state(self) -> None:
        if self._config.enforcement_level.value == 1:
            self._state = SessionState.SCOPED
        elif self._config.enforcement_level.value in (2, 3):
            self._state = SessionState.READ_ONLY

    def current_state(self) -> SessionState:
        if self._state == SessionState.ELEVATED and self.is_elevation_expired():
            self.force_revert()
        return self._state

    def transition(self, trigger: str) -> SessionState:
        if self._state == SessionState.BASELINE and trigger == "l1_session_init":
            self._state = SessionState.SCOPED
        elif self._state == SessionState.SCOPED and trigger == "l2_session_init":
            self._state = SessionState.READ_ONLY
        elif self._state == SessionState.READ_ONLY and trigger == "mutating_action_l3":
            self._state = SessionState.PENDING_APPROVAL
        elif self._state == SessionState.PENDING_APPROVAL and trigger == "approval_granted":
            self._state = SessionState.ELEVATED
            self._elevated_at = time.monotonic()
        elif self._state == SessionState.PENDING_APPROVAL and trigger == "approval_denied":
            self._state = SessionState.READ_ONLY
            self._elevated_at = None
        elif self._state == SessionState.ELEVATED and trigger in (
            "timeout",
            "action_completed",
        ):
            self._state = SessionState.READ_ONLY
            self._elevated_at = None
        else:
            raise ValueError(f"Invalid transition from {self._state} on trigger {trigger}")
        return self._state

    def is_elevation_expired(self) -> bool:
        if self._state != SessionState.ELEVATED or self._elevated_at is None:
            return False
        elapsed = time.monotonic() - self._elevated_at
        return elapsed >= self._config.elevation_timeout_seconds

    def force_revert(self) -> None:
        self._state = SessionState.READ_ONLY
        self._elevated_at = None
