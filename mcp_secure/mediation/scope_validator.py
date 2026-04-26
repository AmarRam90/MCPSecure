from mcp_secure.core.enums import BlockRationale, Decision, EnforcementLevel
from mcp_secure.core.models import ActionJSON, SessionConfig


class ScopeValidator:
    def validate(
        self, action: ActionJSON, session: SessionConfig
    ) -> tuple[Decision, BlockRationale | None]:
        if not action.server or not action.tool:
            return (Decision.BLOCKED, BlockRationale.MALFORMED_ACTION)
        if session.enforcement_level == EnforcementLevel.L1:
            key = f"{action.server}:{action.tool}"
            if key not in session._scope_cache:
                return (Decision.BLOCKED, BlockRationale.OUT_OF_SCOPE)
        return (Decision.ALLOWED, None)
