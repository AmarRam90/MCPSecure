# MCP-Secure: Runtime Access Control Layer for Privilege-Aware LLM Agent Tooling

MCP-Secure is a host-side, model-agnostic security and mediation layer designed to secure the Model Context Protocol (MCP). It acts as a transparent proxy between Large Language Model (LLM) agents and MCP tool servers, ensuring that tool calls are strictly evaluated against session-aware, time-boxed privilege policies before they are executed.

## Core Architecture

The architecture is explicitly decoupled into specific domains to prevent policy bleed and metadata spoofing.

### 1. Mediation Subsystem (`mcp_secure/mediation/`)
The entry point for all tool calls. It intercepts the raw JSON-RPC action from the LLM agent and parses it.
*   **Pipeline (`pipeline.py`)**: The main orchestrator that manages the lifecycle of a tool request.
*   **Scope Validator (`scope_validator.py`)**: Enforces L0/L1 boundaries, ensuring the server and tool are explicitly allowed in the session cache.
*   **Guardrails (`guardrails.py`)**: Enforces rate limits and payload size caps.
*   **Classifier (`classifier.py`)**: Independently derives the tool's true effect (READ, WRITE, SENSITIVE) to prevent malicious metadata injection.

### 2. Policies Subsystem (`mcp_secure/policies/`)
Handles the stateful, privilege-aware decision making.
*   **Engine (`engine.py`)**: Evaluates L2 (Read-Only) and L3 (Approval-Gated) enforcement logic.
*   **Approval Gate (`approval_gate.py`)**: Manages the deterministic rules or human-in-the-loop interventions required to grant temporary privilege elevation for SENSITIVE or WRITE actions.

### 3. Transport Subsystem (`mcp_secure/transport/`)
*   **Bridge (`bridge.py`)**: An asynchronous adapter utilizing the official `mcp` Python SDK to communicate with real MCP servers over standard I/O (stdio). It implements strict execution timeouts to prevent hanging processes.

### 4. Core & State Machine (`mcp_secure/core/`)
*   **State Machine (`state_machine.py`)**: A deterministic Finite State Machine (FSM) that tracks privilege escalation. Elevated privileges automatically revert to a safer baseline upon action completion or timeout.
*   **Models & Enums**: Frozen dataclasses and enums that strictly type the pipeline's data layer.

### 5. Audit & Testing Subsystems
*   **Audit Logger (`mcp_secure/audit/`)**: Emits append-only NDJSON telemetry for every mediated action, capturing timestamps, decisions, and pre/post state transitions.
*   **Attack Harness (`mcp_secure/testing/`)**: An integrated adversarial simulation suite capable of injecting privilege escalation, metadata spoofing, and multi-tool confusion attacks directly into the pipeline.

## Dependency Graph

```mermaid
graph TD
    A[Agent / LLM] -->|Raw Action JSON| B(Mediation Pipeline)
    B --> C{Scope Validator}
    C -->|Allowed| D{Guardrails}
    D -->|Allowed| E{Policy Engine}
    
    E -->|L2 / L3 Logic| F[State Machine]
    E -->|If SENSITIVE/WRITE| G[Approval Gate]
    
    G -->|Approved| H[Transport Bridge]
    E -->|READ Allowed| H
    
    H -->|stdio / async| I[(Live MCP Server)]
    I -->|Observation| H
    H --> B
    B --> J[Audit Logger]
    B -->|Filtered Observation| A
```

## Directory Structure

```text
mcp_secure/
├── core/
│   ├── enums.py          # Enforcement levels, effect categories, states
│   ├── metrics.py        # Safety and latency metric calculations
│   ├── models.py         # Frozen dataclasses (ActionJSON, SessionConfig)
│   └── state_machine.py  # Privilege transition logic (L0-L3)
├── mediation/
│   ├── classifier.py     # Independent Read/Write/Sensitive effect classification
│   ├── guardrails.py     # Rate limits, payload sizes, & fan-out checks
│   ├── pipeline.py       # Main orchestration of tool call processing
│   └── scope_validator.py# Operational boundary & server/tool checks
├── policies/
│   ├── approval_gate.py  # Time-boxed elevation & deterministic override logic
│   └── engine.py         # Level-specific decision logic
├── transport/
│   └── bridge.py         # Async official MCP SDK interception & server communication
├── audit/
│   └── logger.py         # Structured logging of rationales & telemetry
└── testing/
    └── attack_harness.py # Adversarial simulation & injection engine
```

## Getting Started

### Prerequisites
*   Python 3.10+
*   Dependencies: `pip install mcp openai pydantic pytest-asyncio`

### Running the Live Demo
The repository includes an `agent_demo.py` script that hooks up an `AsyncOpenAI` client through the `MCPSecurePipeline` to a live, local Python MCP server (`dummy_mcp_server.py`).

1. Set your OpenAI API Key:
   ```bash
   export OPENAI_API_KEY="sk-your-key-here"
   ```
2. Run the demo:
   ```bash
   python agent_demo.py
   ```
3. Observe how the pipeline securely proxies the `read_file` request, while actively intercepting and blocking the `write_file` request based on the configured L2 (Read-Only) policy.

## Security Guarantees
*   **Constant-Time Guardrails**: Fast, stateful checks before any external I/O.
*   **Time-Boxed Elevation**: Privileges granted for L3 actions automatically expire.
*   **Independent Classification**: Tool effects are derived from trusted internal maps, ignoring caller-supplied metadata.
