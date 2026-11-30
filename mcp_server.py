from mcp.server.fastmcp import FastMCP
from central_tools import list_devices, list_sites, list_groups, get_ssid

mcp = FastMCP("aruba-central")

@mcp.tool()
def show_devices() -> dict:
    """List Aruba Central devices."""
    return list_devices()

@mcp.tool()
def show_sites() -> dict:
    """List Aruba Central sites (includes count)."""
    return list_sites()

@mcp.tool()
def show_groups() -> list:
    """List Aruba Central device groups."""
    return list_groups()

@mcp.tool()
def show_ssid(ssid_name: str) -> dict:
    """Get SSID profile by name."""
    return get_ssid(ssid_name)

if __name__ == "__main__":
    mcp.run()  # stdio transport (best for local dev)