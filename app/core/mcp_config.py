from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class MCPServerConfig(BaseModel):
    """Configuration for the MCP server."""
    name: str = Field("sports", description="Name of the MCP server")
    description: str = Field(
        "MCP Server for Strava OAuth integration",
        description="Description of the MCP server"
    )
    version: str = Field("0.1.0", description="Version of the MCP server")
    capabilities: List[str] = Field(
        ["strava_activities", "strava_athlete"],
        description="Capabilities of the MCP server"
    )
    auth_required: bool = Field(True, description="Whether authentication is required")
    auth_methods: List[str] = Field(
        ["oauth2"],
        description="Authentication methods supported by the MCP server"
    )
    metadata: Dict[str, str] = Field(
        {
            "provider": "strava",
            "api_version": "v3",
            "scope": "read,activity:read",
        },
        description="Additional metadata for the MCP server"
    )


# Default MCP server configuration
DEFAULT_MCP_CONFIG = MCPServerConfig()


def get_mcp_config() -> MCPServerConfig:
    """Get the MCP server configuration."""
    return DEFAULT_MCP_CONFIG
