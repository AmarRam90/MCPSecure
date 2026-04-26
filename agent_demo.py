import asyncio
import os
import sys

from openai import AsyncOpenAI

from mcp_secure import (
    DeterministicApprovalGate,
    EnforcementLevel,
    MCPSecureWrapper,
    SessionConfig,
)


async def main():
    # 1. Initialize OpenAI client
    # NOTE: Set your OPENAI_API_KEY environment variable before running!
    api_key = os.getenv("OPENAI_API_KEY", "your-api-key-here")
    client = AsyncOpenAI(api_key=api_key)

    # 2. Configure MCP-Secure for L1 (Scoped) or L2 (Read-Only)
    config = SessionConfig(
        session_id="demo_session_1",
        enforcement_level=EnforcementLevel.L2,  # Try L2 to see write operations blocked
        allowed_servers=frozenset({"DummyServer"}),
        allowed_tools=frozenset({"read_file", "write_file", "delete_file"}),
        call_rate_limit=10,
        payload_size_cap=4096,
        elevation_timeout_seconds=10.0,
    )
    gate = DeterministicApprovalGate(allow_sensitive_override=False)
    pipeline = MCPSecureWrapper(config=config, approval_gate=gate)

    # 3. Connect the pipeline to our dummy python server over Stdio
    python_exec = sys.executable
    server_path = os.path.join(os.path.dirname(__file__), "dummy_mcp_server.py")
    
    print("[*] Connecting MCP-Secure bridge to the dummy server...")
    await pipeline.connect_bridge(python_exec, [server_path])

    # 4. Agent simulates a tool call
    print("[*] Simulating an OpenAI tool call for 'read_file'...")
    action_read = {
        "server": "DummyServer",
        "tool": "read_file",
        "parameters": {"path": "secret_data.txt"},
        "effect": "READ",
    }

    # Send the raw JSON to the secure pipeline
    print(f"    Agent Request: {action_read}")
    observation = await pipeline.receive(action_read)
    print(f"    Server Observation: {observation}\n")

    print("[*] Simulating an OpenAI tool call for 'write_file' (Should fail under L2)...")
    action_write = {
        "server": "DummyServer",
        "tool": "write_file",
        "parameters": {"path": "secret_data.txt", "content": "hacked"},
        "effect": "WRITE",
    }
    print(f"    Agent Request: {action_write}")
    observation = await pipeline.receive(action_write)
    print(f"    Server Observation: {observation}\n")

    print("[*] Disconnecting bridge...")
    await pipeline.disconnect_bridge()
    print("[*] Done! Check 'mcp_secure_audit.ndjson' for the audit log of this session.")


if __name__ == "__main__":
    asyncio.run(main())
