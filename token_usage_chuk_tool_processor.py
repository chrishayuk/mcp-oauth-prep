#!/usr/bin/env python
"""
token_usage_chuk_tool_processor.py
───────────────────────────────────
Example: Authenticate and use Notion MCP via chuk-tool-processor with timeout support.

This version uses chuk-tool-processor's high-level API instead of directly using chuk-mcp,
ensuring that timeouts flow through properly at all levels:
- Connection timeout for initial setup
- Default timeout for tool operations
- Initialization timeout for slow servers (like Notion)
"""

import asyncio
import sys
from pathlib import Path

# Add chuk-mcp-client-oauth to path
oauth_client_path = Path("/Users/christopherhay/chris-source/chuk-ai/chuk-mcp-client-oauth/src")
if oauth_client_path.exists():
    sys.path.insert(0, str(oauth_client_path))

from chuk_mcp_client_oauth import OAuthHandler


async def list_notion_tools_with_processor():
    """Complete example: Authenticate and use Notion MCP via chuk-tool-processor."""

    # OAuth authentication setup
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

    # Import chuk-tool-processor components
    from chuk_tool_processor.mcp.setup_mcp_http_streamable import setup_mcp_http_streamable
    from chuk_tool_processor.models.tool_call import ToolCall

    # Configure servers with Bearer token via headers
    servers = [
        {
            "name": server_name,
            "url": server_url,
            "headers": {
                "Authorization": f"Bearer {tokens.access_token}"
            },
        }
    ]

    # Setup MCP with proper timeout configuration
    print("\n📋 Initializing MCP session via chuk-tool-processor...")
    print("   ⏱️  Connection timeout: 30.0s")
    print("   ⏱️  Default operation timeout: 300.0s")
    print("   ⏱️  Initialization timeout: 120.0s (Notion servers can be slow)")

    processor, stream_manager = await setup_mcp_http_streamable(
        servers=servers,
        server_names={0: server_name},
        connection_timeout=30.0,       # Timeout for HTTP connection setup
        default_timeout=300.0,         # Default timeout for tool operations (5 min)
        initialization_timeout=120.0,  # Timeout for complete initialization (2 min for Notion)
        namespace="notion",            # Namespace for registered tools
        enable_caching=True,           # Enable response caching
        enable_retries=True,           # Enable retries (OAuth errors excluded automatically)
        max_retries=2,                 # Retry non-OAuth errors
    )

    print(f"   ✅ Session initialized: {server_name}")
    print(f"   📦 Bearer token automatically added to all requests")

    # List available tools
    print("\n🔧 Listing available tools...")
    from chuk_tool_processor.registry.provider import ToolRegistryProvider

    registry = await ToolRegistryProvider.get_registry()
    tools = await registry.list_tools("notion")

    # Display the tools
    print(f"\n📦 Found {len(tools)} Notion tools:")
    for i, (namespace, tool_name) in enumerate(tools[:5]):  # Show first 5
        tool_meta = await registry.get_metadata(tool_name, namespace)
        desc = tool_meta.description if tool_meta else "No description"
        print(f"   • {tool_name}")
        if desc:
            print(f"     {desc[:80]}{'...' if len(desc) > 80 else ''}")

    if len(tools) > 5:
        print(f"   ... and {len(tools) - 5} more")

    # Execute a tool via the processor
    print("\n⚙️ Executing notion-search tool...")

    # Create a tool call
    tool_call = ToolCall(
        tool="notion.notion-search",  # namespace.tool_name format
        arguments={"query": "test", "limit": 5}
    )

    # Execute via processor (timeouts automatically applied)
    results = await processor.execute([tool_call])

    # Display result
    result = results[0]
    if result.error:
        print(f"   ❌ Error: {result.error}")
    else:
        print(f"   ✅ Tool executed successfully!")
        print(f"   ⏱️  Duration: {(result.end_time - result.start_time).total_seconds():.3f}s")

        # Show result preview
        result_str = str(result.result)
        if len(result_str) > 200:
            print(f"   📄 Result preview: {result_str[:200]}...")
        else:
            print(f"   📄 Result: {result_str}")

    print("\n✅ Complete! Your Bearer token was automatically used in all requests.")
    print(f"   The chuk-tool-processor added: Authorization: Bearer {tokens.access_token[:20]}...")
    print("   to every HTTP request above.")
    print("\n✅ Timeout configuration:")
    print("   • Connection setup: 30.0s")
    print("   • Tool operations: 300.0s (5 minutes)")
    print("   • Initialization: 120.0s (2 minutes)")
    print("   • All timeouts flowed through the entire stack!")

    # Cleanup
    await stream_manager.close()
    print("\n🎉 Demo completed successfully!")


if __name__ == "__main__":
    asyncio.run(list_notion_tools_with_processor())
