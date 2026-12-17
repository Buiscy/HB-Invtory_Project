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

        # Tests 7-10: get_product_stock
        stock_tests = [
            ("by SKU", "HB-LAP-1001"),
            ("by numeric id", "13"),
            ("in one branch only", "HB-MON-2102"),
            ("not found", "FAKE-123"),
        ]
        for number, (label, product_id) in enumerate(stock_tests, start=7):
            print(f"\n{number}. get_product_stock ({label}: '{product_id}'):")
            result = await client.call_tool("get_product_stock", {"product_id": product_id})
            print(result.data)

        # Tests 11-14: get_branch_stock
        branch_tests = [
            ("by name", "holb"),
            ("by id", "2"),
            ("not found", "downtown"),
            ("empty", ""),
        ]
        for number, (label, branch) in enumerate(branch_tests, start=11):
            print(f"\n{number}. get_branch_stock ({label}: '{branch}'):")
            result = await client.call_tool("get_branch_stock", {"branch": branch})
            print(result.data)

        # Tests 15-21: check_shopping_list
        list_tests = [
            ("both branches can fill it", [
                {"product_id": "HB-LAP-1001", "quantity": 2},
                {"product_id": "HB-SWT-6201", "quantity": 1},
            ]),
            ("only stone can fill it", [
                {"product_id": "HB-LAP-1001", "quantity": 2},
                {"product_id": "HB-MON-2101", "quantity": 2},
            ]),
            ("needs a split", [
                {"product_id": "HB-MON-2101", "quantity": 2},
                {"product_id": "HB-MON-2102", "quantity": 2},
            ]),
            ("not enough stock", [
                {"product_id": "HB-LAP-1001", "quantity": 10},
            ]),
            ("unknown product", [
                {"product_id": "FAKE-123", "quantity": 1},
            ]),
            ("zero quantity", [
                {"product_id": "HB-LAP-1001", "quantity": 0},
            ]),
            ("empty list", []),
        ]
        for number, (label, items) in enumerate(list_tests, start=15):
            print(f"\n{number}. check_shopping_list ({label}):")
            result = await client.call_tool("check_shopping_list", {"items": items})
            print(result.data)

asyncio.run(main())