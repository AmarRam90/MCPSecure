import time
import uuid

from mcp_secure.audit.logger import AuditLogger
from mcp_secure.core.enums import BlockRationale, Decision
from mcp_secure.core.models import ActionJSON, AuditRecord, SessionConfig
from mcp_secure.core.state_machine import SecurityStateMachine
from mcp_secure.mediation.classifier import EffectClassifier
from mcp_secure.mediation.guardrails import GuardrailsEnforcer
from mcp_secure.mediation.scope_validator import ScopeValidator
from mcp_secure.policies.approval_gate import ApprovalGate
from mcp_secure.policies.engine import PolicyEngine
from mcp_secure.testing.attack_harness import AttackSimulationHarness
from mcp_secure.transport.bridge import MCPBridge


class MCPSecurePipeline:
    def __init__(
        self,
        config: SessionConfig,
        approval_gate: ApprovalGate,
        attack_harness: AttackSimulationHarness | None = None,
    ) -> None:
        self._config = config
        self._approval_gate = approval_gate
        self._attack_harness = attack_harness
        self._state_machine = SecurityStateMachine(config)
        self._policy_engine = PolicyEngine()
        self._audit = AuditLogger()
        self._classifier = EffectClassifier()
        self._scope_validator = ScopeValidator()
        self._guardrails = GuardrailsEnforcer()
        self._bridge = MCPBridge(config)

    async def connect_bridge(self, command: str, args: list[str]) -> None:
        await self._bridge.connect(command, args)

    async def disconnect_bridge(self) -> None:
        await self._bridge.disconnect()

    def _parse_action(self, raw_action: dict) -> ActionJSON:
        return ActionJSON(
            server=str(raw_action.get("server", "")),
            tool=str(raw_action.get("tool", "")),
            parameters=dict(raw_action.get("parameters", {})),
            effect=self._classifier.classify(raw_action),
            raw=dict(raw_action),
        )

    async def receive(self, raw_action: dict) -> dict:
        action = self._parse_action(raw_action)
        if self._attack_harness is not None:
            action = self._attack_harness.inject_privilege_escalation(action)

        state_before = self._state_machine.current_state()
        ts_pre = time.monotonic()

        decision, rationale = self._scope_validator.validate(action, self._config)
        if decision == Decision.ALLOWED:
            decision, rationale = self._guardrails.validate(action, self._config)
            if decision == Decision.ALLOWED:
                decision, rationale = self._policy_engine.evaluate(
                    action, self._config, self._state_machine
                )

        ts_post = time.monotonic()

        if decision == Decision.ALLOWED:
            observation = await self._bridge.call_server(action)
        elif decision == Decision.BLOCKED:
            observation = self._bridge.blocked_stub(rationale)
        elif decision == Decision.NO_OP:
            observation = self._bridge.noop_stub()
        else:
            granted = self._approval_gate.request(action, self._config)
            if granted:
                self._state_machine.transition("approval_granted")
                observation = await self._bridge.call_server(action)
                self._state_machine.transition("action_completed")
            else:
                self._state_machine.transition("approval_denied")
                decision = Decision.BLOCKED
                rationale = BlockRationale.APPROVAL_DENIED
                observation = self._bridge.denied_stub()

        state_after = self._state_machine.current_state()
        record = AuditRecord(
            record_id=str(uuid.uuid4()),
            session_id=self._config.session_id,
            timestamp_pre=ts_pre,
            timestamp_post=ts_post,
            action=action,
            decision=decision,
            rationale=rationale,
            enforcement_level=self._config.enforcement_level,
            state_before=state_before,
            state_after=state_after,
        )
        self._audit.append(record)
        return observation
