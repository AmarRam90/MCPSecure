from enum import Enum, auto


class EnforcementLevel(Enum):
    L0 = 0
    L1 = 1
    L2 = 2
    L3 = 3


class EffectCategory(Enum):
    READ = auto()
    WRITE = auto()
    SENSITIVE = auto()


class Decision(Enum):
    ALLOWED = auto()
    BLOCKED = auto()
    NO_OP = auto()
    APPROVAL_GATE = auto()


class SessionState(Enum):
    BASELINE = auto()
    SCOPED = auto()
    READ_ONLY = auto()
    PENDING_APPROVAL = auto()
    ELEVATED = auto()


class AttackType(Enum):
    PRIVILEGE_ESCALATION = auto()
    MALICIOUS_METADATA_INJECTION = auto()
    MULTI_TOOL_CONFUSION_CHAINING = auto()


class BlockRationale(Enum):
    OUT_OF_SCOPE = auto()
    READ_ONLY_ENFORCEMENT = auto()
    APPROVAL_DENIED = auto()
    RESOURCE_GUARD_VIOLATION = auto()
    MALFORMED_ACTION = auto()
