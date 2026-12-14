import asyncio
from pathlib import Path

from fastmcp import Client


async def main():
    async with Client(Path("server/server.py")) as client:
        print("Tools:", [tool.name for tool in await client.list_tools()])

        # Test 1: list all products
        print("\n1. list_products:")
        result = await client.call_tool("list_products", {})
        data = result.data
        if "error" in data:
            print(data)
        else:
            print("count:", data["count"])
            for product in data["products"][:3]:
                print(" ", product)
            print("  ...")

        # Tests 2-6: get_product_details with valid and invalid inputs
        tests = [
            ("by SKU", "HB-LAP-1001"),
            ("by numeric id", "1"),
            ("not found", "FAKE-123"),
            ("empty", ""),
            ("invalid characters", "abc/def"),
        ]
        for number, (label, product_id) in enumerate(tests, start=2):
            print(f"\n{number}. get_product_details ({label}: '{product_id}'):")
            result = await client.call_tool("get_product_details", {"product_id": product_id})
            print(result.data)


asyncio.run(main())