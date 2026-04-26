import asyncio
from typing import Any

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from mcp_secure.core.enums import BlockRationale, EnforcementLevel
from mcp_secure.core.models import ActionJSON, SessionConfig


class MCPBridge:
    def __init__(self, config: SessionConfig) -> None:
        self._config = config
        self._session: ClientSession | None = None
        self._stdio_ctx = None
        self._stdio_session_ctx = None

    async def connect(self, server_command: str, server_args: list[str]) -> None:
        params = StdioServerParameters(command=server_command, args=server_args)
        self._stdio_ctx = stdio_client(params)
        read, write = await self._stdio_ctx.__aenter__()

        self._stdio_session_ctx = ClientSession(read, write)
        self._session = await self._stdio_session_ctx.__aenter__()
        await self._session.initialize()

    async def disconnect(self) -> None:
        if self._stdio_session_ctx:
            await self._stdio_session_ctx.__aexit__(None, None, None)
        if self._stdio_ctx:
            await self._stdio_ctx.__aexit__(None, None, None)

    async def call_server(self, action: ActionJSON) -> dict:
        if not self._session:
            return {
                "status": "error",
                "error": "Bridge not connected to server",
                "isError": True,
            }

        try:
            # 10 second timeout for calling the tool
            result = await asyncio.wait_for(
                self._session.call_tool(action.tool, action.parameters), timeout=10.0
            )
            # Serialize the result content properly
            return {
                "status": "ok",
                "server": action.server,
                "tool": action.tool,
                "result": [c.model_dump() for c in result.content],
                "isError": getattr(result, "isError", False),
            }
        except asyncio.TimeoutError:
            return {
                "status": "error",
                "error": "Tool execution timed out after 10s",
                "isError": True,
            }
        except Exception as e:
            return {"status": "error", "error": str(e), "isError": True}

    def blocked_stub(self, rationale: BlockRationale | None) -> dict:
        return {
            "status": "blocked",
            "reason": rationale.name.lower() if rationale else "blocked",
            "enforcement_level": self._config.enforcement_level.name,
            "isError": True,
        }

    def denied_stub(self) -> dict:
        return {
            "status": "denied",
            "reason": "approval_denied",
            "enforcement_level": self._config.enforcement_level.name,
            "isError": True,
        }

    def noop_stub(self) -> dict:
        return {
            "status": "no_op",
            "reason": "read_only_enforcement",
            "simulated_result": None,
            "enforcement_level": self._config.enforcement_level.name,
            "isError": False,
        }
