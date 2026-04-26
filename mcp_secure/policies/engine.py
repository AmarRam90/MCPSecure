from mcp_secure.core.enums import BlockRationale, Decision, EffectCategory, EnforcementLevel, SessionState
from mcp_secure.core.models import ActionJSON, SessionConfig
from mcp_secure.core.state_machine import SecurityStateMachine


class PolicyEngine:
    def evaluate(
        self,
        action: ActionJSON,
        session: SessionConfig,
        state_machine: SecurityStateMachine,
    ) -> tuple[Decision, BlockRationale | None]:
        if action.effect == EffectCategory.READ:
            return (Decision.ALLOWED, None)

        if session.enforcement_level == EnforcementLevel.L2:
            return (Decision.NO_OP, BlockRationale.READ_ONLY_ENFORCEMENT)
        if session.enforcement_level == EnforcementLevel.L3:
            if state_machine.current_state() == SessionState.READ_ONLY:
                state_machine.transition("mutating_action_l3")
            return (Decision.APPROVAL_GATE, None)
        return (Decision.ALLOWED, None)
