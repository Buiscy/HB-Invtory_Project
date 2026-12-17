# HBntory

HBntory is a digital stock platform for a business with several branches.
Staff sign in to see and adjust their branch's stock, admins manage users and
branches, and anyone can ask an AI assistant about products and where they are
in stock.

```
Browser
   │
   ▼
Web client (Web-services, :3000)
   ├── sign-in, users, stock ──► Back office API (FastAPI, :8000) ──► MySQL
   │                                    │
   │                                    └── product names ──► Product API (Docker, :5001)
   │
   └── chat question ──► AI Query Service (Flask, :5002) ──► Claude (Anthropic API)
                                   │  runs tools
                                   ▼
                           MCP Server ──► MySQL (read-only) and Product API
```

Product names, SKUs and prices come from the supplier catalog (the Product API).
The database stores only what the catalog does not have: users, branches and the
stock count for each product in each branch.

## The parts

| Part | Folder | What it does | Port | Details |
|---|---|---|---|---|
| Web client | `Web-services/` | The pages people use: chat, sign-in, admin and branch screens | 3000 | [Web-services/README.md](Web-services/README.md) |
| Back office API | `backoffice/DB/` | Users, roles, branches and stock behind a REST API, plus database setup | 8000 | [backoffice/DB/README.md](backoffice/DB/README.md) |
| AI Query Service and MCP server | `product_mcp_server/` | Answers chat questions with Claude, using read-only product and stock tools | 5002 | [product_mcp_server/README.md](product_mcp_server/README.md) |
| Product API | `hbntory-products-api/` | The supplier catalog (a separate repository, run with Docker) | 5001 | its own repository |
| Database | MySQL or MariaDB on this machine | The users, branches and stock tables | 3306 | back office README |

Each section README covers its own endpoints, settings, tests and troubleshooting.
This page covers installing and starting everything together.

## Requirements

- Python 3.12 or newer
- Docker, for the Product API
- MySQL 8.0.16+ or MariaDB 10.2+ installed on this machine (older versions ignore
  the rule that stops stock going negative)
- `git` and `curl`
- An Anthropic API key with credit on the account (only the AI chat needs it)
- A bash shell: Linux, macOS, or Windows with WSL

## Setup

Run every command from the project root, the folder that contains `backoffice/`,
`product_mcp_server/` and `Web-services/`. You only do this once.

**1. Get the Product API.** Clone it inside the project root (add
`hbntory-products-api/` to `.gitignore`, since it is a separate repository):

```bash
git clone https://github.com/hbtn-edu/hbntory-products-api
```

**2. Prepare MySQL.** Make sure MySQL (or MariaDB) is installed and running, with
a user that is allowed to create databases: setup creates the `hbntory` database
itself. You put that user's name and password in `DATABASE_URL` in step 4.

**3. Install the Python packages.** One virtual environment and one
`requirements.txt` serve every part:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**4. Add your settings.** Copy the template and fill it in. The file is named
`.env`, sits in the project root and is shared by every part. Never commit it.

```bash
cp .env.example .env
```

| Variable | Example | What it is |
|---|---|---|
| `DATABASE_URL` | `mysql+pymysql://USER:PASSWORD@127.0.0.1:3306/hbntory` | The database, using the MySQL user from step 2 |
| `JWT_SECRET` | a long random string | Signs login tokens. Create one with `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `PRODUCT_API_URL` | `http://localhost:5001` | Base address of the Product API |
| `ANTHROPIC_API_KEY` | `sk-ant-...` | Key for the AI chat |
| `ANTHROPIC_MODEL` | `claude-haiku-5-5` | Claude model the chat uses |

If the database password contains `@`, `/` or `#`, URL-encode it (`@` becomes `%40`).

**5. Start the Product API** in a second terminal, and check it. The next step
needs it running:

```bash
cd hbntory-products-api
docker compose up --build
```

```bash
curl http://localhost:5001/health
```

**6. Set up the database.** This creates the tables, the branches, sample stock
for every catalog product, and the admin user. It asks you to choose the admin
password (at least 8 characters). It is safe to run again.

The Product API must be running first: setup asks it for the product list so it
can create a stock row for each product in each branch. If it cannot reach the
API, setup says so and creates stock for 10 placeholder products instead. Start
the API and run setup again to add the real ones.

```bash
python3 backoffice/DB/setup.py
```

Add `--demo-users` to also create one test account per branch, with random
passwords printed once. All the options are in the
[back office README](backoffice/DB/README.md#initial-data).

## Start

Run each part in its own terminal, from the project root. MySQL must already
be running.

```bash
# back office API
./backoffice/DB/run.sh
```

```bash
# web client
./Web-services/run.sh
```

```bash
# Product API
cd hbntory-products-api
docker compose up --build
```

```bash
# AI Query Service (virtual environment active)
source .venv/bin/activate
python product_mcp_server/ai_service/app.py
```

Start the Product API before the back office when you can: the back office adds
stock rows for any new catalog products when it starts.

## Use it

| What | Address |
|---|---|
| Web client | http://localhost:3000 (or http://127.0.0.1:3000) |
| Back office API docs | http://localhost:8000/docs |
| AI Query Service health | http://127.0.0.1:5002/health |
| Product API health | http://localhost:5001/health |

- **Ask the assistant:** open the chat page (no sign-in) and ask, for example,
  "What does the holb branch have in stock?"
- **Sign in as admin** with the password you chose in setup, to manage users and
  their branches, passwords and status.
- **Sign in as a branch user** to see that branch's stock and add or remove units.
  Create branch users on the admin page, or use `--demo-users` in setup.

## Check that it works

With the back office running:

```bash
./backoffice/DB/smoke_test.sh
```

It runs about 50 checks and prints `PASS` or `FAIL` for each. Tests for the AI
service and the MCP tools are listed in the
[AI service README](product_mcp_server/README.md#manual-testing).

## Where to find details

| I want to know about... | Go to |
|---|---|
| The pages, how sign-in works, ports and addresses | [Web-services/README.md](Web-services/README.md) |
| API endpoints, roles, database setup options, security, tests | [backoffice/DB/README.md](backoffice/DB/README.md) |
| Chat questions, MCP tools, the `/api/v1/query` endpoint, error types | [product_mcp_server/README.md](product_mcp_server/README.md) |
| What each setting does | `.env.example` and the settings tables in the section READMEs |

## Project layout

```
HB-Invtory_Project/
├── backoffice/DB/          back office API (FastAPI) and database setup
├── product_mcp_server/     MCP server and AI Query Service
├── Web-services/           web client (HTML, CSS, JavaScript)
├── hbntory-products-api/   Product API (separate repository, cloned in step 1)
├── requirements.txt        Python packages for every part
├── .env.example            settings template (copy to .env)
└── README.md
```

## Stopping and restarting

- Press Ctrl+C in each terminal. That also stops the Product API containers.
- Your data stays in MySQL between runs.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `command not found: uvicorn`, or `No module named ...` | The virtual environment is not active or the packages are missing. Run `source .venv/bin/activate` and `pip install -r requirements.txt` |
| Product names show `(removed from catalog)`, or the chat cannot find products | The Product API is not running. Check `curl http://localhost:5001/health` |
| `Can't connect to MySQL` or a database error | MySQL is not running, or `DATABASE_URL` is wrong. Use `127.0.0.1`, not `localhost` |
| The browser blocks requests (CORS) | The page was opened from an address the servers do not allow. Use `http://localhost:3000` or `http://127.0.0.1:3000`, or add your address to the allowed origins (`allow_origins` in `backoffice/DB/api.py`, `origins` in `product_mcp_server/ai_service/app.py`) |
| The chat says the AI service is unavailable | `ANTHROPIC_API_KEY` is missing or the account has no credit |
| `Address already in use` | An earlier copy is still running. Stop it, or find the process with `lsof -i :8000` (use the port named in the message) |

## Future changes

- **Run MySQL in Docker too.** The database is installed on the host for now.
  Adding it as a container (with a compose file alongside the Product API) would
  remove the local MySQL install from setup and make the whole stack start the
  same way on any machine.
- **Stop doubling up between the AI service/MCP server and the back office.** Both
  parts do some of the same jobs with their own copies of the code and their own
  library choices:
  - **One Product API client.** `product_mcp_server/server/server.py` and
    `backoffice/DB/api_funcs.py` each call the same endpoint, page through the
    same results and handle failures separately. Merging them into one shared
    module, with the name cache and error handling in one place, means a change to
    the API is made once. This needs the project to be importable as a package, or
    a shared folder both can import from.
  - **One HTTP library.** The MCP server uses `httpx` and the back office uses
    `requests`. Settling on one removes a dependency and makes the two clients
    easier to merge.
  - **One description of the tables.** The back office defines `users`, `branches`
    and `stock` with SQLAlchemy models (`models.py`), while the MCP server writes
    its own SQL against the same tables. Reusing the models for the read-only
    queries would mean a schema change happens in one place.
  - **One set of shared packages.** `sqlalchemy`, `pymysql` and `python-dotenv` are
    needed by both. They are already in the single root `requirements.txt`, but each
    part still has its own settings-loading and database-connection code, which
    could be shared at the same time.
