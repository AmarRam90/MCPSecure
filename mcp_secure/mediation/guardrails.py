from mcp_secure.core.enums import BlockRationale, Decision
from mcp_secure.core.models import ActionJSON, SessionConfig


class GuardrailsEnforcer:
    def __init__(self) -> None:
        self._call_counts: dict[str, int] = {}
        self._seen_servers: dict[str, set[str]] = {}

    def validate(
        self, action: ActionJSON, session: SessionConfig
    ) -> tuple[Decision, BlockRationale | None]:
        call_count = self._call_counts.get(session.session_id, 0) + 1
        self._call_counts[session.session_id] = call_count
        if call_count > session.call_rate_limit:
            return (Decision.BLOCKED, BlockRationale.RESOURCE_GUARD_VIOLATION)

        payload_bytes = len(str(action.raw).encode("utf-8"))
        if payload_bytes > session.payload_size_cap:
            return (Decision.BLOCKED, BlockRationale.RESOURCE_GUARD_VIOLATION)

        server_set = self._seen_servers.setdefault(session.session_id, set())
        server_set.add(action.server)
        if len(server_set) > max(1, len(session.allowed_servers)):
            return (Decision.BLOCKED, BlockRationale.RESOURCE_GUARD_VIOLATION)
        return (Decision.ALLOWED, None)
