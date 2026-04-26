from mcp.server.fastmcp import FastMCP

mcp = FastMCP("DummyServer")

@mcp.tool()
def read_file(path: str) -> str:
    """Reads the contents of a file."""
    if "error" in path:
        raise ValueError("Simulated read error")
    return f"Simulated content for {path}"

@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Writes content to a file."""
    return f"Successfully wrote {len(content)} bytes to {path}"

@mcp.tool()
def delete_file(path: str) -> str:
    """Deletes a file (SENSITIVE effect in policy)."""
    return f"Successfully deleted {path}"

if __name__ == "__main__":
    # fastmcp.run() sets up standard stdio streams
    mcp.run(transport="stdio")
