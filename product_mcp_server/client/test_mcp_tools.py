import asyncio
import json
import sys
from pathlib import Path

# Let Python find the ai_service folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_service.mcp_tools import create_client, get_tools_for_claude, call_tool  # noqa: E402


async def main():
    async with create_client() as client:
        tools = await get_tools_for_claude(client)
        print(f"{len(tools)} tools in Claude's format:")
        for tool in tools:
            print(f"- {tool['name']}: {tool['description'].splitlines()[0]}")

        print("\nInput schema for check_shopping_list:")
        schema = next(t for t in tools if t["name"] == "check_shopping_list")["input_schema"]
        print(json.dumps(schema, indent=2))

        print("\nCalling get_product_stock('HB-LAP-1001'):")
        print(await call_tool(client, "get_product_stock", {"product_id": "HB-LAP-1001"}))


asyncio.run(main())
