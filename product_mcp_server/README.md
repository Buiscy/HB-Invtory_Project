# HBntory MCP Server

## Description

An MCP (Model Context Protocol) server built with FastMCP that connects to the
HBntory External Product API, a read-only supplier catalog. It exposes product
catalog data as tools an AI agent can call: listing available products and
getting details for a single product.

The server only reads catalog metadata (names, SKUs, categories, suppliers,
prices). It does not store anything and does not handle stock or inventory
quantities; those belong to the HBntory application.

## Requirements

- Python 3.10 or newer
- Python packages: `fastmcp`, `httpx`, `python-dotenv` (installed via `requirements.txt`)
- Docker and Docker Compose (to run the External Product API)
- The HBntory External Product API running at `http://localhost:5001`

## Setup

1. Start the External Product API (in its own repo, in a separate terminal):

   ```bash
   cd ~/hbntory-products-api
   docker compose up --build
   ```

   Check that it is running:

   ```bash
   curl http://localhost:5001/health
   ```

2. Create and activate a virtual environment in this folder:

   ```bash
   cd product_mcp_server
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your `.env` file from the example:

   ```bash
   cp .env.example .env
   ```

   | Variable | Default | Description |
   |---|---|---|
   | `PRODUCT_API_URL` | `http://localhost:5001` | Base URL of the External Product API |

## How to Run the Server

From the `product_mcp_server` folder, with the virtual environment active:

```bash
python server/server.py
```

The server uses the stdio transport, so it is normally started by an MCP client
rather than run on its own. To start it and call its tools in one step, run the
test script:

```bash
python client/test_server.py
```

## Available Tools

### `list_products`

Lists all available products in the supplier catalog, with a short summary of
each. Fetches every page from the API, so the full catalog is returned.
Discontinued products are not included.

**Input:** none

**Output (success):**

```json
{
  "count": 39,
  "products": [
    {
      "id": 4,
      "sku": "HB-MON-2102",
      "name": "24 inch Compact Monitor",
      "category": "Displays",
      "brand": "LabForge",
      "unit_price": 169.99,
      "currency": "USD"
    }
  ]
}
```

If the catalog is empty, returns:
`{"count": 0, "products": [], "message": "No products found."}`

### `get_product_details`

Gets full details for one product.

**Input:**

| Name | Type | Required | Description |
|---|---|---|---|
| `product_id` | string | yes | Numeric id (e.g. `"1"`) or SKU (e.g. `"HB-LAP-1001"`) |

**Output (success):**

```json
{
  "id": 1,
  "sku": "HB-LAP-1001",
  "name": "Holberton Student Laptop 14",
  "description": "Training catalog item for HBntory integration: holberton student laptop 14.",
  "category": "Laptops",
  "brand": "Holberton",
  "unit_price": 799.0,
  "currency": "USD",
  "discontinued": false,
  "weight_kg": 1.35,
  "tags": ["student", "portable", "linux-ready"],
  "supplier_id": "SUP-HBT-001",
  "supplier_name": "Holberton Tools Co."
}
```

Only the fields the agent needs are returned. Duplicate fields and internal
supplier data from the API (contact email, reliability score, etc.) are left out.

## Error Handling

The server never fails silently. All communication with the Product API goes
through one helper function (`call_api`), which turns every failure into the
same error shape so the agent can read it and explain it to the user:

```json
{"error": "<error_type>", "message": "<what went wrong>"}
```

| Error type | When it happens |
|---|---|
| `invalid_input` | `product_id` is empty, or contains characters other than letters, numbers and hyphens |
| `not_found` | The API returns `404` for the requested product |
| `api_error` | The API returns any other error status (e.g. `503`) |
| `api_timeout` | The API does not respond within 5 seconds |
| `api_unavailable` | The API cannot be reached (not running, or wrong URL) |

- Invalid input is rejected before calling the API. Restricting `product_id` to
  letters, numbers and hyphens also stops input like `../health` from reaching
  other API endpoints.
- An empty product list is **not** treated as an error: it returns a normal
  result with `count: 0` and a message.

## Manual Testing

Two test scripts are included:

- `client/test_server.py` starts the MCP server and calls its tools like an MCP client would (tests 1–6).
- `client/test_errors.py` calls the `call_api` helper directly to simulate API failures that the tools don't expose (tests 7–8).

```bash
python client/test_server.py
python client/test_errors.py
```

| # | Test | How | Result |
|---|---|---|---|
| 1 | List products | `list_products` | ✅ `count: 39` with product summaries |
| 2 | Details by SKU | `get_product_details("HB-LAP-1001")` | ✅ Full product returned |
| 3 | Details by numeric id | `get_product_details("1")` | ✅ Same product as test 2 |
| 4 | Product not found | `get_product_details("FAKE-123")` | ✅ `not_found` |
| 5 | Empty id | `get_product_details("")` | ✅ `invalid_input` |
| 6 | Invalid characters | `get_product_details("abc/def")` | ✅ `invalid_input` |
| 7 | API error | `call_api` with `force_error=true` | ✅ `api_error` (status 503) |
| 8 | API timeout | `call_api` with `simulate_delay_ms=750`, timeout lowered to 0.5 s | ✅ `api_timeout` |
| 9 | API unavailable | Stop the Docker API, run `test_server.py` | ✅ `api_unavailable` |

## Project Structure

```
product_mcp_server/
├── server/
│   └── server.py        # FastMCP server: call_api helper and tool definitions
├── client/
│   ├── test_server.py   # calls each tool through an MCP client (tests 1-6)
│   └── test_errors.py   # simulates API errors and timeouts (tests 7-8)
├── .env.example         # template for settings (PRODUCT_API_URL)
├── requirements.txt     # Python dependencies
└── README.md
```

## Roadmap

### LLM Agent

An LLM-driven agent using the Anthropic API (Claude) that connects to this MCP
server and decides which tools to call to answer questions about the product
catalog.