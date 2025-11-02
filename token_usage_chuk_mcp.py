import asyncio
from chuk_mcp.transports.http import http_client, StreamableHTTPParameters
from chuk_mcp.protocol.messages import send_initialize, send_tools_list, send_tools_call
from chuk_mcp_client_oauth import OAuthHandler

async def list_notion_tools():
    """Complete example: Authenticate and list Notion MCP tools using chuk-mcp."""
    handler = OAuthHandler()
    server_name = "notion-mcp"
    server_url = "https://mcp.notion.com/mcp"

    # Authenticate (uses cached tokens if available)
    print("🔐 Authenticating with Notion MCP...")
    tokens = await handler.ensure_authenticated_mcp(
        server_name=server_name,
        server_url=server_url,
        scopes=["read", "write"]
    )
    print(f"✅ Authenticated! Token: {tokens.access_token[:20]}...")

    # Configure transport with Bearer token
    http_params = StreamableHTTPParameters(
        url=server_url,
        timeout=300.0,
        enable_streaming=True,
        bearer_token=tokens.access_token,  # Bearer token automatically added to all requests
    )

    # Connect and use MCP
    async with http_client(http_params) as (read_stream, write_stream):
        # Initialize MCP session
        print("\n📋 Initializing MCP session...")
        init_result = await send_initialize(read_stream, write_stream)
        print(f"   ✅ Session initialized: {init_result.serverInfo.name}")

        # List tools (Bearer token automatically included)
        print("\n🔧 Listing available tools...")
        tools_response = await send_tools_list(read_stream, write_stream)
        tools = tools_response.tools if hasattr(tools_response, "tools") else []

        # Display the tools
        print(f"\n📦 Found {len(tools)} Notion tools:")
        for tool in tools[:5]:  # Show first 5
            name = tool.name if hasattr(tool, "name") else "Unknown"
            desc = tool.description if hasattr(tool, "description") else ""
            print(f"   • {name}")
            if desc:
                print(f"     {desc[:80]}{'...' if len(desc) > 80 else ''}")
        if len(tools) > 5:
            print(f"   ... and {len(tools) - 5} more")

        # Execute a tool (Bearer token automatically included)
        print("\n⚙️ Executing notion-search tool...")
        tool_result = await send_tools_call(
            read_stream,
            write_stream,
            "notion-search",
            {"query": "test", "limit": 5},
        )

        content = tool_result.content if hasattr(tool_result, "content") else []
        print(f"   ✅ Tool executed, returned {len(content)} content item(s)")

    print("\n✅ Complete! Your Bearer token was automatically used in all requests.")
    print(f"   The chuk-mcp transport added: Authorization: Bearer {tokens.access_token[:20]}...")
    print("   to every HTTP request above.")


asyncio.run(list_notion_tools())
