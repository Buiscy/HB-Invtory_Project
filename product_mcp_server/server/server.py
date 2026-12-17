import os
from itertools import combinations

import httpx
from dotenv import load_dotenv
from fastmcp import FastMCP
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

load_dotenv()
API_URL = os.getenv("PRODUCT_API_URL", "http://localhost:5001")
TIMEOUT_SECONDS = 5

DATABASE_URL = os.getenv("DATABASE_URL")

# One shared connection setup for the stock database (read-only queries only)
engine = None
if DATABASE_URL:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        connect_args={"connect_timeout": TIMEOUT_SECONDS},
    )

class ShoppingItem(BaseModel):
    """One line of a shopping list."""
    product_id: str  # numeric id or SKU
    quantity: int

mcp = FastMCP("HBntory Product Server")


def call_api(path, params=None):
    """Call the Product API.

    Returns a pair (data, error). On success error is None;
    on failure data is None and error explains what went wrong.
    """
    try:
        response = httpx.get(
            f"{API_URL}{path}",
            params=params,
            timeout=TIMEOUT_SECONDS)
    except httpx.TimeoutException:
        return None, {
            "error": "api_timeout",
            "message": f"The Product API did not respond within {TIMEOUT_SECONDS} seconds.",
        }
    except httpx.RequestError:
        return None, {
            "error": "api_unavailable",
            "message": f"Could not connect to the Product API at {API_URL}.",
        }
    # 200 OK: the request succeeded, so return the JSON data from the API
    if response.status_code == 200:
        return response.json(), None
    # 404 Not Found: the API has no product with that id or SKU
    if response.status_code == 404:
        return None, {"error": "not_found", "message": "Product not found."}
    # Any other status (e.g. 503 from force_error=true) means the API itself
    # had a problem
    return None, {
        "error": "api_error",
        "message": f"The Product API returned an error (status {response.status_code}).",
    }


def fetch_all_products():
    """Fetch every product, page by page. Returns (products, error)."""
    products = []
    offset = 0
    while True:
        data, error = call_api(
            "/api/v1/products", {"limit": 100, "offset": offset})
        if error:
            return None, error

        batch = data.get("results", [])
        products.extend(batch)
        offset += len(batch)

        if not batch or offset >= data.get("count", offset):
            return products, None

def query_db(sql, params=None):
    """Run a read-only query on the stock database.

    Returns a pair (rows, error), like call_api. rows is a list of dicts.
    """
    if engine is None:
        return None, {
            "error": "db_not_configured",
            "message": "DATABASE_URL is not set, so stock data is unavailable.",
        }
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql), params or {})
            rows = [dict(row) for row in result.mappings()]
        return rows, None
    except SQLAlchemyError:
        return None, {
            "error": "db_unavailable",
            "message": "Could not read stock data from the database.",
        }

@mcp.tool
def list_products() -> dict:
    """List all available products in the supplier catalog.

    Returns a short summary of each product (id, SKU, name, category,
    brand, price). Discontinued products are not included.
    Use get_product_details to see everything about one product.
    """

    items, error = fetch_all_products()
    if error:
        return error

    products = []
    for item in items:
        products.append({
            "id": item["id"],
            "sku": item["sku"],
            "name": item["name"],
            "category": item["category"],
            "brand": item["brand"],
            "unit_price": item["unit_price"],
            "currency": item["currency"],
        })

    if not products:
        return {"count": 0, "products": [], "message": "No products found."}

    return {"count": len(products), "products": products}


@mcp.tool
def get_product_details(product_id: str) -> dict:
    """Get full details for one product.

    product_id can be the numeric id (e.g. "1") or the SKU (e.g. "HB-LAP-1001").
    Returns all catalog fields: description, supplier, price, tags, and more.
    """
    product_id = product_id.strip()

    if not product_id:
        return {"error": "invalid_input",
                "message": "product_id cannot be empty."}
    if not product_id.replace("-", "").isalnum():
        return {
            "error": "invalid_input",
            "message": f"'{product_id}' is not a valid product id or SKU. "
            "Use only letters, numbers and hyphens.",
        }

    data, error = call_api(f"/api/v1/products/{product_id}")
    if error:
        if error["error"] == "not_found":
            error["message"] = f"No product found with id or SKU '{product_id}'."
        return error

    # Return only the fields the agent needs (skip duplicates and internal
    # supplier data)
    return {
        "id": data["id"],
        "sku": data["sku"],
        "name": data["name"],
        "description": data["description"],
        "category": data["category"],
        "brand": data["brand"],
        "unit_price": data["unit_price"],
        "currency": data["currency"],
        "discontinued": data["discontinued"],
        "weight_kg": data["weight_kg"],
        "tags": data["tags"],
        "supplier_id": data["supplier_id"],
        "supplier_name": data["supplier_name"],
    }

@mcp.tool
def get_product_stock(product_id: str) -> dict:
    """Get the stock of one product across all branches.

    product_id can be the numeric id (e.g. "1") or the SKU (e.g. "HB-LAP-1001").
    Returns the product name, the stock in each branch, and the total.
    """
    product_id = product_id.strip()

    if not product_id:
        return {"error": "invalid_input", "message": "product_id cannot be empty."}
    if not product_id.replace("-", "").isalnum():
        return {
            "error": "invalid_input",
            "message": f"'{product_id}' is not a valid product id or SKU. "
                       "Use only letters, numbers and hyphens.",
        }

    # Look the product up in the Product API first: this confirms it exists
    # and gives us its numeric id, which is what the stock table uses
    product, error = call_api(f"/api/v1/products/{product_id}")
    if error:
        if error["error"] == "not_found":
            error["message"] = f"No product found with id or SKU '{product_id}'."
        return error

    rows, error = query_db(
        """
        SELECT b.id AS branch_id, b.name AS branch_name, s.stock
        FROM stock s
        JOIN branches b ON b.id = s.branch_id
        WHERE s.prod_id = :prod_id
        ORDER BY b.name
        """,
        {"prod_id": product["id"]},
    )
    if error:
        return error

    result = {
        "product_id": product["id"],
        "sku": product["sku"],
        "name": product["name"],
        "total_stock": sum(row["stock"] for row in rows),
        "branches": rows,
    }
    if not rows:
        result["message"] = "This product has no stock records in any branch."
    return result

@mcp.tool
def get_branch_stock(branch: str) -> dict:
    """List the products available (stock above 0) in one branch.

    branch can be the branch name (e.g. "stone") or its numeric id (e.g. "2").
    Returns each in-stock product's name, SKU and quantity.
    """
    branch = branch.strip()

    if not branch:
        return {"error": "invalid_input", "message": "branch cannot be empty."}
    if not branch.replace("-", "").replace(" ", "").isalnum():
        return {
            "error": "invalid_input",
            "message": f"'{branch}' is not a valid branch name or id.",
        }

    # Find the branch by id (if it's a number) or by name
    if branch.isdigit():
        rows, error = query_db("SELECT id, name FROM branches WHERE id = :value", {"value": int(branch)})
    else:
        rows, error = query_db("SELECT id, name FROM branches WHERE name = :value", {"value": branch})
    if error:
        return error

    if not rows:
        # Tell the agent which branches do exist, so it can correct itself
        all_branches, error = query_db("SELECT name FROM branches ORDER BY name")
        names = [row["name"] for row in all_branches] if not error else []
        return {
            "error": "not_found",
            "message": f"No branch found with name or id '{branch}'.",
            "available_branches": names,
        }
    found = rows[0]

    stock_rows, error = query_db(
        "SELECT prod_id, stock FROM stock WHERE branch_id = :branch_id AND stock > 0",
        {"branch_id": found["id"]},
    )
    if error:
        return error

    # Get real product names from the Product API (never invent them)
    catalog, error = fetch_all_products()
    if error:
        return error
    products_by_id = {item["id"]: item for item in catalog}

    products = []
    for row in stock_rows:
        item = products_by_id.get(row["prod_id"])
        products.append({
            "product_id": row["prod_id"],
            "sku": item["sku"] if item else None,
            "name": item["name"] if item else None,
            "stock": row["stock"],
        })
    products.sort(key=lambda product: product["name"] or "")

    result = {
        "branch_id": found["id"],
        "branch_name": found["name"],
        "product_count": len(products),
        "products": products,
    }
    if not products:
        result["message"] = "This branch has no products in stock."
    return result

@mcp.tool
def check_shopping_list(items: list[ShoppingItem]) -> dict:
    """Check whether a shopping list can be filled from branch stock.

    Each item has a product_id (numeric id or SKU) and a quantity.
    Returns the branches that can fill the whole list on their own. If no
    single branch can, returns a plan splitting the list across branches.
    If there is not enough stock even across all branches, says what is short.
    """
    if not items:
        return {"error": "invalid_input", "message": "The shopping list cannot be empty."}
    if len(items) > 20:
        return {"error": "invalid_input", "message": "The shopping list can have at most 20 items."}

    # Check each item, look it up in the Product API, and combine repeated products
    requested = {}  # numeric product id -> sku, name and total quantity
    for item in items:
        product_id = item.product_id.strip()
        if not product_id or not product_id.replace("-", "").isalnum():
            return {
                "error": "invalid_input",
                "message": f"'{item.product_id}' is not a valid product id or SKU.",
            }
        if item.quantity < 1:
            return {
                "error": "invalid_input",
                "message": f"The quantity for '{product_id}' must be at least 1.",
            }

        product, error = call_api(f"/api/v1/products/{product_id}")
        if error:
            if error["error"] == "not_found":
                error["message"] = f"No product found with id or SKU '{product_id}'."
            return error

        entry = requested.setdefault(product["id"], {
            "product_id": product["id"],
            "sku": product["sku"],
            "name": product["name"],
            "quantity": 0,
        })
        entry["quantity"] += item.quantity

    # Build a table of stock: {branch name: {product id: units}}
    branches, error = query_db("SELECT name FROM branches ORDER BY name")
    if error:
        return error
    stock = {branch["name"]: {} for branch in branches}

    for prod_id in requested:
        rows, error = query_db(
            """
            SELECT b.name AS branch_name, s.stock
            FROM stock s
            JOIN branches b ON b.id = s.branch_id
            WHERE s.prod_id = :prod_id
            """,
            {"prod_id": prod_id},
        )
        if error:
            return error
        for row in rows:
            stock[row["branch_name"]][prod_id] = row["stock"]

    def available(branch_names, prod_id):
        """Total units of one product across a group of branches."""
        return sum(stock[name].get(prod_id, 0) for name in branch_names)

    def can_fill(branch_names):
        """True if this group of branches has enough of every item."""
        return all(
            available(branch_names, prod_id) >= entry["quantity"]
            for prod_id, entry in requested.items()
        )

    result = {"items": list(requested.values())}

    # Case 1: one or more branches can fill the whole list on their own
    single = [name for name in stock if can_fill([name])]
    if single:
        result.update({
            "can_fulfill": True,
            "single_branch_options": single,
            "message": f"The whole list can be filled from one branch: {', '.join(single)}.",
        })
        return result

    # Case 2: not enough stock even with all branches combined
    shortages = []
    for prod_id, entry in requested.items():
        total = available(stock.keys(), prod_id)
        if total < entry["quantity"]:
            shortages.append({
                "sku": entry["sku"],
                "name": entry["name"],
                "requested": entry["quantity"],
                "available_total": total,
            })
    if shortages:
        result.update({
            "can_fulfill": False,
            "single_branch_options": [],
            "shortages": shortages,
            "message": "The list cannot be filled: some items do not have enough stock across all branches.",
        })
        return result

    # Case 3: find the smallest group of branches that can fill it together
    for size in range(2, len(stock) + 1):
        for group in combinations(stock, size):
            if not can_fill(group):
                continue

            plan = {name: [] for name in group}
            for prod_id, entry in requested.items():
                still_needed = entry["quantity"]
                # Take from the branch with the most of this product first
                for name in sorted(group, key=lambda n: stock[n].get(prod_id, 0), reverse=True):
                    take = min(still_needed, stock[name].get(prod_id, 0))
                    if take > 0:
                        plan[name].append({"sku": entry["sku"], "name": entry["name"], "quantity": take})
                        still_needed -= take
                    if still_needed == 0:
                        break

            result.update({
                "can_fulfill": True,
                "single_branch_options": [],
                "split_plan": {name: lines for name, lines in plan.items() if lines},
                "message": "No single branch has everything, but these branches together "
                           f"can fill the list: {', '.join(group)}.",
            })
            return result

if __name__ == "__main__":
    mcp.run(show_banner=False)
