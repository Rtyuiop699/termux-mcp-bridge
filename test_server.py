from fastmcp import FastMCP

mcp = FastMCP("Termux MCP Bridge")

@mcp.tool()
def ping() -> str:
    """اختبار اتصال Termux MCP Bridge."""
    return "Termux MCP Bridge is working"

if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8765,
        log_level="info"
    )
