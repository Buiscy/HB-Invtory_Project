# HBntory MCP Server and AI Query Service
 
This folder contains two parts of the HBntory project:
 
1. **MCP Server** (`server/`): a FastMCP server that exposes product catalog
   data (from the HBntory External Product API) and branch stock data (from the
   HBntory MySQL database) as read-only tools.
2. **AI Query Service** (`ai_service/`): an independent backend service with a
   REST endpoint. It receives a user question, lets an AI agent (Claude, via the
   Anthropic API) call the MCP tools, and returns an answer grounded in real
   product and stock data.
 
```
Client Web Interface
   │  POST /api/v1/query  {"question": "..."}
   ▼
AI Query Service (Flask, REST)  ──►  Claude (Anthropic API)
   │  the agent runs the tools Claude asks for
   ▼
MCP Server (FastMCP)
   ├──► External Product API   (product catalog)
   └──► MySQL database         (branches and stock, read-only)
```
 
## Requirements
 
- Python 3.10 or newer
- Python packages (installed via `requirements.txt`): `fastmcp`, `httpx`,
  `python-dotenv`, `sqlalchemy`, `pymysql`, `anthropic`, `flask`
- Docker (to run the External Product API and MySQL)
- An Anthropic API key from the Claude Console, with credit on the account
 
## Setup
 
1. **Start the External Product API** (in its own repo):
 
   ```bash
   cd ~/hbntory-products-api
   docker compose up --build
   curl http://localhost:5001/health
   ```
 
2. **Start MySQL with the HBntory database.** The database is created and filled
   by the backoffice code (`backoffice/DB/main.py`), which creates the
   `branches` and `stock` tables. For local development, MySQL runs in Docker:
 
   ```bash
   docker run -d --name hbntory-mysql \
     -e MYSQL_ROOT_PASSWORD=rootpass -e MYSQL_DATABASE=hbntory \
     -e MYSQL_USER=holb -e MYSQL_PASSWORD=root \
     -p 3306:3306 -v hbntory-mysql-data:/var/lib/mysql mysql:8.4
   ```
 
   Notes for running the backoffice setup against this container:
 
   - `main.py` only creates the branches when the `hbntory` database does not
     exist yet, so drop the empty one first:
     `docker exec -it hbntory-mysql mysql -u root -prootpass -e "DROP DATABASE hbntory;"`
   - Use `127.0.0.1` (not `localhost`) as the host, so the connection goes over
     TCP to the container instead of looking for a local MySQL socket.
   - All stock starts at 0; set test quantities with `UPDATE stock ...` queries.
 
3. **Create and activate a virtual environment, and install dependencies:**
 
   ```bash
   cd product_mcp_server
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
 
4. **Create your `.env` file from the example and fill in your values:**
 
   ```bash
   cp .env.example .env
   ```
 
   | Variable | Example | Description |
   |---|---|---|
   | `PRODUCT_API_URL` | `http://localhost:5001` | Base URL of the External Product API |
   | `DATABASE_URL` | `mysql+pymysql://USER:PASSWORD@127.0.0.1:3306/hbntory` | Stock database connection |
   | `ANTHROPIC_API_KEY` | `sk-ant-...` | Anthropic API key (never commit this) |
   | `ANTHROPIC_MODEL` | `claude-haiku-5-5` | Claude model used by the agent |
 
## How to Run
 
**AI Query Service** (starts the MCP server automatically for each request):
 
```bash
python ai_service/app.py
```
 
The service listens on `http://127.0.0.1:5002`. Open that address in a browser
to use the chatbox (requires the `Client_web/` folder at the repo root).
 
**MCP Server on its own** (normally started by an MCP client over stdio):
 
```bash
python server/server.py
```
 
## Client Communication: REST
 
The AI Query Service uses **REST** for client communication. Each question is
answered independently (no conversation history is needed), so a single
request/response is a natural fit; a persistent WebSocket connection is not
required.
 
### `POST /api/v1/query`
 
**Request:**
 
```json
{"question": "Which branches have the Holberton Student Laptop 14?"}
```
 
**Response (200):**
 
```json
{
  "answer": "The Holberton Student Laptop 14 (SKU HB-LAP-1001) is available at two branches:\n\n- holb: 5 units\n- stone: 2 units",
  "tool_calls": [
    {"tool": "list_products", "input": {}, "error": null},
    {"tool": "get_product_stock", "input": {"product_id": "HB-LAP-1001"}, "error": null}
  ],
  "usage": {"input_tokens": 11674, "output_tokens": 175}
}
```
 
- `tool_calls` lists every tool the agent used, so tool usage can be observed
  and debugged. Each call is also logged by the service (`Tool call: ...`).
- `usage` shows the tokens used for the question.
 
| Status | When |
|---|---|
| `200` | An answer was produced (including "not found" or "unavailable" answers) |
| `400` | `question` is missing, empty, or longer than 1000 characters |
| `503` | The Anthropic API could not be reached |
 
### `GET /health`
 
Returns `{"status": "ok"}` when the service is running.
 
### `GET /` (chat page)
 
Serves the Client Web Interface from the `Client_web/` folder at the repo root
(only `.html`, `.css`, `.js`, `.ico` and `.png` files are served). Open
**http://127.0.0.1:5002** in a browser to use the chatbox.
 
Because the page and the API are served from the same address, the chatbox
calls `/api/v1/query` directly and no CORS setup is needed. The chatbox sends
`{"question": "..."}` and displays the `answer` field of the response.
 
## Supported Question Types
 
| # | Question type | Example | Tools used |
|---|---|---|---|
| 1 | Product details | "What is the price of the 27 inch Lab Monitor?" | `list_products`, `get_product_details` |
| 2 | Where a product is available | "Which branches have the Holberton Student Laptop 14?" | `get_product_stock` |
| 3 | What products are available in a branch | "What does the holb branch have in stock?" | `get_branch_stock` |
| 4 | Which branches can supply a shopping list | "I need 2 27 inch lab monitors and 2 24 inch compact monitors. Where should I go?" | `check_shopping_list` |
 
If the user names a product instead of giving its SKU, the agent first uses
`list_products` to find it. If several products match, it asks which one.
 
**Out-of-scope questions** (orders, stock changes, accounts, unrelated topics)
get a fixed reply, and no tools are called:
 
> Sorry, I can only help with product details, where a product is available,
> what a branch has in stock, and which branches can supply a shopping list.
 
The full agent instructions are in `ai_service/system_prompt.md`.
 
## Grounded Responses
 
The agent must not invent product names, product details, stock quantities, or
branch availability. This is enforced in three ways:
 
1. **Facts only come from tools.** The system prompt tells the agent to use
   only tool results, and to say clearly when information is unavailable.
2. **Calculations happen in code, not in the model.** Whether a shopping list
   can be filled (by one branch, split across branches, or not at all) is
   computed by `check_shopping_list`, so the agent never adds up stock itself.
3. **Tools return names with the data.** Stock results include the real product
   names and SKUs from the Product API, so the agent does not need to recall them.
 
The tools also limit what the agent can see: it gets only the fields it needs
(no supplier contact details, no user accounts, no raw database access).
 
## Stock-Query Strategy
 
Stock access is provided by **extending the MCP server with stock-query tools**.
 
- The tools run fixed, read-only `SELECT` queries on the `branches` and `stock`
  tables. Values are passed as query parameters, so the agent can never run its
  own SQL.
- The `users` table is never queried, and no tool can change stock.
- The stock table stores the Product API's numeric product id, so stock tools
  first look the product up in the Product API (accepting a numeric id or SKU).
  This confirms the product exists and adds its real name to the result.
 
## Available MCP Tools
 
### `list_products`
 
Lists all available products (discontinued products are excluded), with a short
summary of each: id, SKU, name, category, brand, price.
 
**Input:** none
 
### `get_product_details`
 
Gets full details for one product.
 
| Input | Type | Description |
|---|---|---|
| `product_id` | string | Numeric id (e.g. `"1"`) or SKU (e.g. `"HB-LAP-1001"`) |
 
**Output:** id, sku, name, description, category, brand, unit_price, currency,
discontinued, weight_kg, tags, supplier_id, supplier_name.
 
### `get_product_stock`
 
Gets the stock of one product across all branches.
 
| Input | Type | Description |
|---|---|---|
| `product_id` | string | Numeric id or SKU |
 
**Output:**
 
```json
{
  "product_id": 1,
  "sku": "HB-LAP-1001",
  "name": "Holberton Student Laptop 14",
  "total_stock": 7,
  "branches": [
    {"branch_id": 1, "branch_name": "holb", "stock": 5},
    {"branch_id": 2, "branch_name": "stone", "stock": 2}
  ]
}
```
 
### `get_branch_stock`
 
Lists the products in stock (quantity above 0) in one branch.
 
| Input | Type | Description |
|---|---|---|
| `branch` | string | Branch name (e.g. `"stone"`) or numeric id (e.g. `"2"`) |
 
**Output:** branch id and name, `product_count`, and a list of products with
`product_id`, `sku`, `name`, and `stock`. If the branch does not exist, the
`not_found` error includes `available_branches` so the agent can tell the user
which branches exist.
 
### `check_shopping_list`
 
Checks whether a shopping list can be filled from branch stock.
 
| Input | Type | Description |
|---|---|---|
| `items` | list | 1–20 items, each `{"product_id": string, "quantity": integer}` |
 
**Output:** `can_fulfill`, the requested `items`, a `message`, and one of:
 
- `single_branch_options`: branches that can fill the whole list on their own;
- `split_plan`: if no single branch can, the smallest group of branches that can
  fill it together, with what to take from each;
- `shortages`: if even all branches combined do not have enough, what is short.
 
## Error Handling
 
Nothing fails silently. Every tool error uses the same shape, so the agent can
read it and explain it to the user:
 
```json
{"error": "<error_type>", "message": "<what went wrong>"}
```
 
| Error type | Where | When it happens |
|---|---|---|
| `invalid_input` | MCP tools, endpoint | Empty or invalid product id / branch, quantity below 1, empty or too long list or question |
| `not_found` | MCP tools | Unknown product (API returns `404`) or unknown branch |
| `api_error` | MCP tools | The Product API returns another error status (e.g. `503`) |
| `api_timeout` | MCP tools | The Product API does not respond within 5 seconds |
| `api_unavailable` | MCP tools | The Product API cannot be reached |
| `db_unavailable` | MCP tools | The stock database cannot be reached or queried |
| `db_not_configured` | MCP tools | `DATABASE_URL` is not set |
| `tool_error` | AI service | An MCP tool call itself fails (e.g. invalid arguments) |
| `ai_unavailable` | AI service | The Anthropic API cannot be reached (returns `503`) |
| `too_many_steps` | AI service | The agent made more than 8 tool-calling rounds without answering |
 
When a tool returns an error, the agent explains it in plain words (for example
"the stock information is unavailable right now, please try again later")
instead of guessing an answer.
 
## Manual Testing
 
Make sure the Product API and MySQL containers are running.
 
| Script | What it tests | Run |
|---|---|---|
| `client/test_server.py` | All 5 MCP tools, including invalid input and not-found cases | `python client/test_server.py` |
| `client/test_errors.py` | Product API error (`503`) and timeout | `python client/test_errors.py` |
| `client/test_mcp_tools.py` | The agent's MCP connection: tool list, input schemas, one tool call | `python client/test_mcp_tools.py` |
| `client/test_claude.py` | The Anthropic API key and model | `python client/test_claude.py` |
| `client/test_agent.py` | The agent directly, with one question of each type | `python client/test_agent.py` |
| `client/test_query.py` | The REST endpoint (requires `ai_service/app.py` running) | `python client/test_query.py` |
 
### MCP tool results
 
Test data: `holb` has 5 laptops (HB-LAP-1001), 3 24" monitors (HB-MON-2102) and
1 switch (HB-SWT-6201); `stone` has 2 laptops, 4 27" monitors (HB-MON-2101) and
6 switches.
 
| Test | Result |
|---|---|
| `list_products` | ✅ 39 products |
| `get_product_details` by SKU and by numeric id | ✅ Full product |
| `get_product_details` with unknown, empty, or invalid id | ✅ `not_found` / `invalid_input` |
| `get_product_stock` by SKU and by numeric id | ✅ Stock per branch and total |
| `get_product_stock` with unknown product | ✅ `not_found` |
| `get_branch_stock` by name and by id | ✅ In-stock products of that branch |
| `get_branch_stock` with unknown or empty branch | ✅ `not_found` (with branch list) / `invalid_input` |
| `check_shopping_list`: both branches can fill it | ✅ `single_branch_options: holb, stone` |
| `check_shopping_list`: only one branch can | ✅ `single_branch_options: stone` |
| `check_shopping_list`: needs a split | ✅ `split_plan`: 24" from holb, 27" from stone |
| `check_shopping_list`: not enough stock | ✅ `shortages`: 10 requested, 7 available |
| `check_shopping_list`: unknown product, zero quantity, empty list | ✅ `not_found` / `invalid_input` |
| Product API returns `503` | ✅ `api_error` |
| Product API too slow | ✅ `api_timeout` |
| Product API stopped | ✅ `api_unavailable` |
| MySQL stopped | ✅ `db_unavailable` (product-only tools keep working) |
 
### AI Query Service results (`POST /api/v1/query`)
 
| Test | Question | Result |
|---|---|---|
| Product details | "What is the price of the 27 inch Lab Monitor?" | ✅ $229.50, from `list_products` |
| Where available | "Which branches have the Holberton Student Laptop 14?" | ✅ holb 5, stone 2 |
| Branch stock | "What does the holb branch have in stock?" | ✅ The 3 in-stock products |
| Shopping list | "Can one branch give me 2 Student Laptop 14s and 2 27 inch Lab Monitors?" | ✅ Yes, stone |
| Not enough stock | "I need 10 Holberton Student Laptop 14s." | ✅ Only 7 available, per branch |
| Ambiguous product | "Tell me about the Holberton Student Laptop." | ✅ Asks whether the 14 or 16 is meant |
| Unknown product | "Do you have the UltraMega Gaming Phone X?" | ✅ Says it is not in the catalog |
| Unknown branch | "What does the downtown branch have?" | ✅ Not found, lists holb and stone |
| Out of scope | "Can you write me a poem?" | ✅ Fixed reply, no tools called |
| Empty question / missing field | `""` / `{"text": ...}` | ✅ `400 invalid_input` |
| Database down | "Which branches have the Holberton Student Laptop 14?" | ✅ Says stock is unavailable, no numbers invented |
| Product API down | "What is the price of the 27 inch Lab Monitor?" | ✅ Says product information is unavailable |
 
## Known Limitations
 
- **Prompt rules are not guaranteed.** In testing, the model sometimes offered
  services the system does not have (such as holding or ordering products).
  Listing forbidden actions was not enough; giving it an allowed alternative
  ("only offer to check another product, branch, or shopping list") fixed it.
- **Finding products by name** uses `list_products`, which returns the whole
  catalog. This is fine for 39 products but uses more tokens per question.
- **Each request starts a new MCP server process.** This is simple and keeps
  requests independent, but adds a little startup time.
- **The chat page must be served by this Flask app.** If the Client Web
  Interface is ever run from a different address (another port or server),
  CORS headers will need to be added to the Flask app.
 
## Project Structure
 
```
product_mcp_server/
├── server/
│   └── server.py            # MCP server: Product API helper, stock queries, 5 tools
├── ai_service/
│   ├── app.py               # Flask app: POST /api/v1/query, GET /health, serves the chat page
│   ├── agent.py             # Agent loop: Claude ↔ MCP tools, logs every tool call
│   ├── mcp_tools.py         # Connects to the MCP server, lists and calls its tools
│   └── system_prompt.md     # Agent rules: supported questions, grounding, out-of-scope reply
├── client/
│   ├── test_server.py       # MCP tool tests
│   ├── test_errors.py       # Product API error and timeout tests
│   ├── test_mcp_tools.py    # Agent-to-MCP connection test
│   ├── test_claude.py       # Anthropic API key test
│   ├── test_agent.py        # Agent tests, one question per type
│   └── test_query.py        # REST endpoint tests
├── .env.example             # Settings template (no secrets)
├── .gitignore
├── requirements.txt
└── README.md
```
 