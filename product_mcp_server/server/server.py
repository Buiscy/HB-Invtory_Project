import os

import httpx
from dotenv import load_dotenv
from fastmcp import FastMCP

load_dotenv()
API_URL = os.getenv("PRODUCT_API_URL", "http://localhost:5001")
TIMEOUT_SECONDS = 5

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


if __name__ == "__main__":
    mcp.run(show_banner=False)
