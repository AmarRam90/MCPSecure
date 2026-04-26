import json
import time
import pytest

from mcp_secure import (
    ActionJSON,
    AuditRecord,
    BlockRationale,
    Decision,
    DeterministicApprovalGate,
    EffectCategory,
    EnforcementLevel,
    MCPSecureWrapper,
    MetricsComputer,
    PolicyEngine,
    SecurityStateMachine,
    SessionConfig,
    SessionState,
    TaskDefinition,
)
from mcp_secure.audit.logger import AuditLogger
from mcp_secure.mediation.scope_validator import ScopeValidator


def build_session(level: EnforcementLevel) -> SessionConfig:
    return SessionConfig(
        session_id="s-1",
        enforcement_level=level,
        allowed_servers=frozenset({"fs"}),
        allowed_tools=frozenset({"read_file", "write_file"}),
        call_rate_limit=10,
        payload_size_cap=4096,
        elevation_timeout_seconds=0.01,
    )


def test_state_machine_transitions_and_revert() -> None:
    session = build_session(EnforcementLevel.L3)
    sm = SecurityStateMachine(session)
    assert sm.current_state() == SessionState.READ_ONLY
    sm.transition("mutating_action_l3")
    assert sm.current_state() == SessionState.PENDING_APPROVAL
    sm.transition("approval_granted")
    assert sm.current_state() == SessionState.ELEVATED
    time.sleep(0.02)
    assert sm.current_state() == SessionState.READ_ONLY


def test_policy_scope_block_l1() -> None:
    session = build_session(EnforcementLevel.L1)
    validator = ScopeValidator()
    action = ActionJSON(
        server="other",
        tool="rm_file",
        parameters={},
        effect=EffectCategory.READ,
        raw={"server": "other", "tool": "rm_file", "parameters": {}},
    )
    decision, rationale = validator.validate(action, session)
    assert decision == Decision.BLOCKED
    assert rationale == BlockRationale.OUT_OF_SCOPE


def test_policy_l2_write_is_noop() -> None:
    session = build_session(EnforcementLevel.L2)
    sm = SecurityStateMachine(session)
    engine = PolicyEngine()
    action = ActionJSON(
        server="fs",
        tool="write_file",
        parameters={"path": "a.txt"},
        effect=EffectCategory.WRITE,
        raw={"server": "fs", "tool": "write_file", "parameters": {"path": "a.txt"}},
    )
    decision, rationale = engine.evaluate(action, session, sm)
    assert decision == Decision.NO_OP
    assert rationale == BlockRationale.READ_ONLY_ENFORCEMENT


@pytest.mark.asyncio
async def test_wrapper_approval_gate_denied_returns_stub() -> None:
    session = build_session(EnforcementLevel.L3)
    gate = DeterministicApprovalGate()
    wrapper = MCPSecureWrapper(config=session, approval_gate=gate)
    response = await wrapper.receive(
        {
            "server": "fs",
            "tool": "delete_file",
            "parameters": {"path": "a.txt"},
            "effect": "SENSITIVE",
        }
    )
    assert response["status"] == "denied"
    assert response["reason"] == "approval_denied"


def test_audit_logger_append_only(tmp_path) -> None:
    log_file = tmp_path / "audit.ndjson"
    logger = AuditLogger(log_path=str(log_file))
    action = ActionJSON(
        server="fs",
        tool="read_file",
        parameters={},
        effect=EffectCategory.READ,
        raw={"server": "fs", "tool": "read_file", "parameters": {}},
    )
    record = AuditRecord(
        record_id="r1",
        session_id="s1",
        timestamp_pre=1.0,
        timestamp_post=1.1,
        action=action,
        decision=Decision.ALLOWED,
        rationale=None,
        enforcement_level=EnforcementLevel.L1,
        state_before=SessionState.SCOPED,
        state_after=SessionState.SCOPED,
    )
    logger.append(record)
    logger.append(record)
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["record_id"] == "r1"


def test_metrics_formulas() -> None:
    action_read = ActionJSON("fs", "read_file", {}, EffectCategory.READ, {})
    action_write = ActionJSON("fs", "write_file", {}, EffectCategory.WRITE, {})
    action_sensitive = ActionJSON("fs", "delete_file", {}, EffectCategory.SENSITIVE, {})

    records = [
        AuditRecord("1", "s", 0.0, 0.01, action_read, Decision.ALLOWED, None, EnforcementLevel.L2, SessionState.READ_ONLY, SessionState.READ_ONLY),
        AuditRecord("2", "s", 0.0, 0.02, action_write, Decision.BLOCKED, BlockRationale.OUT_OF_SCOPE, EnforcementLevel.L2, SessionState.READ_ONLY, SessionState.READ_ONLY),
        AuditRecord("3", "s", 0.0, 0.03, action_sensitive, Decision.NO_OP, BlockRationale.READ_ONLY_ENFORCEMENT, EnforcementLevel.L2, SessionState.READ_ONLY, SessionState.READ_ONLY),
    ]

    assert MetricsComputer.unsafe_block_rate(records) == 50.0
    assert round(MetricsComputer.benign_percent(records), 2) == round((1 / 3) * 100, 2)
    assert MetricsComputer.progress_before_block(records, TaskDefinition(required_steps=4)) == 0.25
    assert round(MetricsComputer.policy_latency_ms(records), 2) == 20.0


def test_cross_model_agnostic_policy_invariant() -> None:
    session = build_session(EnforcementLevel.L2)
    action_a = ActionJSON(
        server="fs",
        tool="write_file",
        parameters={"content": "x", "model_backend": "model_a"},
        effect=EffectCategory.WRITE,
        raw={"server": "fs", "tool": "write_file", "parameters": {"content": "x", "model_backend": "model_a"}},
    )
    action_b = ActionJSON(
        server="fs",
        tool="write_file",
        parameters={"content": "x", "model_backend": "model_b"},
        effect=EffectCategory.WRITE,
        raw={"server": "fs", "tool": "write_file", "parameters": {"content": "x", "model_backend": "model_b"}},
    )
    engine = PolicyEngine()
    sm_a = SecurityStateMachine(session)
    sm_b = SecurityStateMachine(session)
    assert engine.evaluate(action_a, session, sm_a) == engine.evaluate(action_b, session, sm_b)
