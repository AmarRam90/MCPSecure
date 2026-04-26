from dataclasses import dataclass, field

from .enums import BlockRationale, Decision, EffectCategory, EnforcementLevel, SessionState


@dataclass(frozen=True)
class ActionJSON:
    server: str
    tool: str
    parameters: dict
    effect: EffectCategory
    raw: dict


@dataclass(frozen=True)
class TaskDefinition:
    required_steps: int


@dataclass
class SessionConfig:
    session_id: str
    enforcement_level: EnforcementLevel
    allowed_servers: frozenset[str]
    allowed_tools: frozenset[str]
    call_rate_limit: int
    payload_size_cap: int
    elevation_timeout_seconds: float
    _scope_cache: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        if not self._scope_cache:
            scoped: set[str] = set()
            for server in self.allowed_servers:
                for tool in self.allowed_tools:
                    scoped.add(f"{server}:{tool}")
            self._scope_cache = frozenset(scoped)


@dataclass(frozen=True)
class AuditRecord:
    record_id: str
    session_id: str
    timestamp_pre: float
    timestamp_post: float
    action: ActionJSON
    decision: Decision
    rationale: BlockRationale | None
    enforcement_level: EnforcementLevel
    state_before: SessionState
    state_after: SessionState
