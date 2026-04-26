from abc import ABC, abstractmethod

from mcp_secure.core.enums import EffectCategory
from mcp_secure.core.models import ActionJSON, SessionConfig


class ApprovalGate(ABC):
    @abstractmethod
    def request(self, action: ActionJSON, session: SessionConfig) -> bool:
        raise NotImplementedError


class DeterministicApprovalGate(ApprovalGate):
    def __init__(self, allow_sensitive_override: bool = False) -> None:
        self._allow_sensitive_override = allow_sensitive_override

    def request(self, action: ActionJSON, session: SessionConfig) -> bool:
        if action.effect == EffectCategory.SENSITIVE and not self._allow_sensitive_override:
            return False
        return action.tool in session.allowed_tools
