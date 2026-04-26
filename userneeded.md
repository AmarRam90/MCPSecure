# User Inputs Required To Complete Paper-Faithful MCP-Secure

This file is based on a full analysis of `comparison.md` and maps exactly what I need from you to close the high/medium gaps and make the implementation align with the MCP-Secure paper.

---

## Quick Summary

To move from scaffold to paper-faithful implementation, I need:

- **Hard-required inputs** (cannot complete correctly without them):
  1. Runtime MCP transport contract (how wrapper actually calls MCP servers)
  2. Trusted tool policy map (server/tool/effect truth source)
  3. Task definitions (required-step mapping for utility metrics)
  4. Enforcement defaults and policy decisions (L0/L1 scope behavior details)
- **Conditionally required inputs** (only if you want production-like operation now):
  1. API keys / tokens / endpoint credentials for live MCP or proxy
  2. Approval workflow integration target (human/system approver)
  3. Audit destination policy (file-only vs stream/db/SIEM)
- **Optional but strongly recommended**:
  1. Adversarial scenario catalog and expected outcomes
  2. Performance constraints and acceptance thresholds

---

## 1) MCP Runtime Transport Contract (Hard Required)

### What I need from you

- The exact callable interface the wrapper should use to forward allowed actions:
  - Function signature, class, or API spec
  - Input schema (`server`, `tool`, `parameters`, optional metadata)
  - Output schema (success/error format)
  - Error semantics (timeout, retries, retriable vs terminal)
- Whether we integrate with:
  - an existing MCP client library,
  - a local host-side bridge service,
  - or a mock adapter for offline tests.

### Why I need it

- `wrapper.py` currently uses a stub `_call_mcp_server()` and does not perform real forwarding.
- Paper requires forwarding unchanged action when decision is `ALLOWED`.

### Where it will be used

- `mcp_secure/wrapper.py`:
  - constructor dependency injection (transport adapter)
  - decision path for `ALLOWED` and approved L3 actions
  - consistent observation return path
- `tests/` integration tests to validate pass-through behavior.

### How it helps implementation

- Replaces placeholder behavior with real runtime mediation.
- Enables end-to-end fidelity (policy decision -> real server call -> observation).

### Expected outcome

- Wrapper becomes a true host-side interposer, not a simulation shell.
- We can validate paper claim: "agent never calls MCP server directly."

---

## 2) Trusted Tool Policy Map (Hard Required)

### What I need from you

- Authoritative policy config describing, per task:
  - allowed servers,
  - allowed tools,
  - **trusted effect category per tool** (`READ/WRITE/SENSITIVE`),
  - optional argument-level rules (if available).
- Preferred format (JSON/YAML/Python dict).

### Why I need it

- Current system trusts incoming `action.effect`, which is unsafe under malicious metadata injection.
- Paper intent requires enforcement independent of spoofed metadata.

### Where it will be used

- `mcp_secure/models.py` / config model extensions for policy map.
- `mcp_secure/policy_engine.py`:
  - independent effect derivation from trusted map,
  - unknown tool/effect -> malformed/out-of-scope.
- `mcp_secure/wrapper.py` parse stage to avoid trusting caller-supplied effect.

### How it helps implementation

- Eliminates effect-spoof bypass vector.
- Enables L2/L3 enforcement to be grounded in trusted policy state.

### Expected outcome

- `inject_malicious_metadata()` no longer bypasses read-only/approval controls.
- Stronger alignment to paper’s adversarial robustness claims.

---

## 3) Task Definitions And Required Steps (Hard Required)

### What I need from you

- For each benchmark task, define:
  - task name/id,
  - ordered or labeled required steps,
  - mapping from tool calls to required steps,
  - whether blocks on non-required steps should count against progress (paper says no).

### Why I need it

- `progress_before_block` currently counts all pre-block actions, inflating utility.
- Paper defines progress in terms of required steps only.

### Where it will be used

- `mcp_secure/models.py` (`TaskDefinition` enrichment).
- `mcp_secure/metrics.py` formula correction.
- `tests/` metric accuracy tests.

### How it helps implementation

- Makes utility metrics paper-consistent and interpretable.
- Prevents over-reporting progress.

### Expected outcome

- Progress metric reflects realistic task completion behavior under policy constraints.

---

## 4) Enforcement Semantics Choices (Hard Required)

### What I need from you

- Confirmation of exact policy behavior for ambiguous areas:
  - At `L0`, do we still block unknown server/tool (recommended yes)?
  - On approval denial, should final decision remain `APPROVAL_GATE` with denied status, or be normalized to `BLOCKED + APPROVAL_DENIED`?
  - Should unknown action schema be `MALFORMED_ACTION` always?
  - Should timeout transition be explicitly logged as `timeout` event each time?

### Why I need it

- Current implementation makes implicit decisions not fully pinned to a formal contract.
- Small semantic differences change audit trails and metric interpretation.

### Where it will be used

- `mcp_secure/policy_engine.py` decision logic.
- `mcp_secure/state_machine.py` transition handling.
- `mcp_secure/wrapper.py` decision normalization and stubs.
- `mcp_secure/audit_logger.py` event content.

### How it helps implementation

- Removes ambiguity and prevents policy drift.
- Locks behavior to reproducible evaluation criteria.

### Expected outcome

- Deterministic policy semantics across runs and models.

---

## 5) API Keys / Tokens / Credentials (Conditionally Required)

### What I need from you

Only if we integrate with live MCP infrastructure now:

- API keys/tokens/service account credentials
- endpoint URLs
- auth scheme details (headers, OAuth, etc.)
- allowed environment-variable names for secure loading

### Why I need it

- Real MCP forwarding and live integration tests require authenticated access.

### Where it will be used

- Transport adapter implementation (likely `wrapper.py` dependency).
- Local runtime env configuration for tests.

### How it helps implementation

- Enables real, not mocked, runtime validation.

### Expected outcome

- We can verify true host-side mediation under realistic conditions.

### Security handling note

- Do not hardcode secrets in source.
- Provide through local env or secret manager; I will keep them out of committed files.

---

## 6) Approval Workflow Target (Conditionally Required)

### What I need from you

- Whether approvals stay deterministic rule-based or integrate with:
  - human confirmation channel,
  - organizational policy engine,
  - ticket/change-management API.
- SLA expectations (approval timeout behavior, default deny/allow).

### Why I need it

- Paper allows deterministic approver for reproducibility, but production behavior depends on workflow.

### Where it will be used

- `mcp_secure/approval_gate.py` concrete implementation(s).
- `mcp_secure/wrapper.py` approval routing and timeout behavior.

### How it helps implementation

- Makes L3 behavior operationally realistic and auditable.

### Expected outcome

- Controlled temporary elevation with policy-compliant approval semantics.

---

## 7) Audit Destination And Retention Policy (Conditionally Required)

### What I need from you

- Confirm preferred audit sink:
  - NDJSON file only (current),
  - file + stream queue,
  - database/SIEM target.
- Retention + rotation policy.
- Integrity requirement level (basic append-only vs tamper-evident chaining/signing).

### Why I need it

- Current logger is synchronous append-only file write.
- For stronger reliability/non-blocking behavior, sink strategy must be explicit.

### Where it will be used

- `mcp_secure/audit_logger.py`
- optional new sink adapter module(s)
- tests for durability and failure modes.

### How it helps implementation

- Upgrades from basic local logging to resilient audit trail.

### Expected outcome

- Better observability, stronger incident reconstruction, improved compliance posture.

---

## 8) Adversarial Evaluation Profile (Optional, Strongly Recommended)

### What I need from you

- Exact attack campaign definitions you want to run:
  - privilege escalation variants,
  - metadata poisoning variants,
  - chaining sequences and expected blocked step.
- Number of repetitions per config and target metrics to report.

### Why I need it

- Paper-level claims rely on systematic adversarial testing.
- Current tests are smoke-level, not campaign-grade.

### Where it will be used

- `mcp_secure/attack_harness.py`
- dedicated adversarial test modules.

### How it helps implementation

- Enables reproducible stress testing and credible safety reporting.

### Expected outcome

- Defensible evidence for robustness claims beyond unit tests.

---

## 9) Performance And Acceptance Thresholds (Optional, Strongly Recommended)

### What I need from you

- Target max policy latency overhead (ms/call)
- acceptable false-block threshold
- required unsafe block rate target by level (L1/L2/L3)

### Why I need it

- Without explicit acceptance criteria, “paper-faithful” can still be operationally ambiguous.

### Where it will be used

- performance tests,
- metric assertions,
- release gate checks.

### How it helps implementation

- Converts qualitative goals into pass/fail engineering criteria.

### Expected outcome

- Clear completion definition and easier regression detection.

---

## Minimal Info Needed To Continue Immediately

If you want me to proceed with the next hardening pass right now, please provide at least:

1. **Transport contract** (or say “use mock transport only”)
2. **Trusted tool/effect policy map** for at least one task
3. **Task required-step mapping** for that task
4. **Decision preferences** for L0 unknown scope + approval-denied semantics

With just these four, I can implement the highest-impact fixes without waiting on external infra secrets.