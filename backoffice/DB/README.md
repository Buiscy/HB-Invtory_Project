# hbntory

Back-office inventory system for a multi-branch business. It tracks stock per
branch, controls who can see and change what, and exposes everything through a
REST API (FastAPI) for the web client in `Web-services/`.

This is the back office section of the HBntory project. For the whole system and
how to start each part, see the [project README](../../README.md).

Product names, SKUs and prices live in the supplier catalog (the External
Product API). This project stores only what the catalog does not have:
**users, branches, and stock counts per branch**, keyed by the catalog's product
id. Names are looked up over HTTP when needed and cached for 5 minutes.

```
Product API (catalog)        --names--> api_funcs.py --+
                                                        +--> api.py (FastAPI) --> front end
MySQL / MariaDB: users, branches, stock <-- models.py --+
```

## Requirements

- Python 3.12 or newer
- MySQL 8.0.16+ or MariaDB 10.2+ (older versions silently ignore the CHECK
  constraints that stop stock going negative)
- The External Product API, at `PRODUCT_API_URL` (default `http://localhost:5001`).
  It must be running when you run setup, which uses it to find the products to
  create stock for. Afterwards, without it, stock still works but product names
  are missing
- The Python packages in `requirements.txt` in the project root, which is shared
  by every part of the project

## Quick start

All commands run from the project root (the folder that contains `backoffice/`).

**1. Virtual environment and dependencies**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**2. Create `.env`** in the project root (copy `.env.example`; never commit it).
The code finds it by searching upward from `backoffice/DB/`, so there is nothing
to configure. The back office needs these values:

```
DATABASE_URL=mysql+pymysql://USER:PASSWORD@127.0.0.1:3306/hbntory
JWT_SECRET=<long random string>
PRODUCT_API_URL=http://localhost:5001
```

Use `127.0.0.1` rather than `localhost` so the connection goes over TCP.
Generate the secret with `python3 -c "import secrets; print(secrets.token_hex(32))"`.
If the database password contains `@`, `/` or `#`, URL-encode it (`@` becomes `%40`).
The MySQL user needs permission to create databases, because setup creates
`hbntory` if it does not exist.

**3. Initialise the database** (the Product API must be running: setup reads the
product list from it)

```bash
python3 backoffice/DB/setup.py
```

It asks for the admin password (hidden, typed twice). See
[Initial data](#initial-data) for the options.

**4. Start the API**

```bash
./backoffice/DB/run.sh
```

The API is at `http://127.0.0.1:8000`. Interactive docs are at `/docs`: click
**Authorize**, log in, and try any endpoint. Use `PORT=9000 ./backoffice/DB/run.sh`
for another port.

**5. Check that it works**

```bash
./backoffice/DB/smoke_test.sh
```

## Configuration

| Variable | Used by | Purpose |
|---|---|---|
| `DATABASE_URL` | setup, API | SQLAlchemy URL of the database (required) |
| `JWT_SECRET` | API | Signs login tokens (required) |
| `PRODUCT_API_URL` | setup, API | Base URL of the Product API, default `http://localhost:5001` |
| `ADMIN_PASSWORD` | setup | Admin password; skips the prompt (optional) |
| `ADMIN_USERNAME` | setup, smoke test | Admin account name, default `admin` |
| `PORT` | run.sh | API port, default `8000` |
| `BASE` | smoke test | API URL to test, default `http://127.0.0.1:8000` |
| `SMOKE_USER` | smoke test | Name of the reusable test user, default `smoke_user` |

Variables already set in your shell take priority over `.env`.

## Initial data

`setup.py` prepares a working system and is safe to re-run. It:

1. creates the database (MySQL/MariaDB) and tables if they are missing
2. creates the branches `holb` and `stone` (edit `BRANCHES` in `setup.py`)
3. creates sample stock: one row per branch per product in the Product API's
   catalog, with a random quantity from 0 to 100 (always the same numbers on a
   fresh install). If the API cannot be reached, it uses placeholder products 1 to
   10 instead and tells you; run setup again once the API is up to add the rest
4. creates one admin user

Existing branches, stock rows and users are never overwritten, so re-running
setup after the catalog grows adds only the missing stock rows.

**The admin password is never in the code or the database.** It comes from
`ADMIN_PASSWORD`, `--generate-password` (printed once) or a hidden prompt, must
be at least 8 characters, and only its argon2 hash is stored.

| Option | Effect |
|---|---|
| `--generate-password` | Create a random admin password and print it once |
| `--reset-admin-password` | Set a new password for an existing admin |
| `--demo-users` | Also create `<branch>_user` accounts (random passwords, printed once) for testing branch access |

Setup runs as one transaction, so a failure leaves nothing half-created.

## API

Authentication uses a bearer token. Log in with form data, then send the token
on every request:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  --data-urlencode "username=admin" --data-urlencode "password=YOUR_PASSWORD" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/branches
```

Tokens last 8 hours. A user's status is re-checked on every request, so a
deactivated user is locked out immediately, even with a valid token.

**Roles.** `admin` users have no branch and can see and change everything.
`common` users belong to one branch and can only see and change that branch's
stock. This is enforced on the server.

| Method | Path | Who | Purpose |
|---|---|---|---|
| POST | `/auth/login` | anyone | Exchange username and password for a token |
| GET | `/me` | any user | The logged-in user |
| GET | `/branches` | any user | Admins: all branches. Common: their own |
| GET | `/branches/{branch_id}/stock` | own branch / admin | Stock rows for a branch, with product names |
| GET | `/products/{prod_id}/stock` | admin | One product across all branches |
| PUT | `/stock/{item_id}` | own branch / admin | Set stock to an exact value (0 or more) |
| POST | `/stock/{item_id}/adjust` | own branch / admin | Add or subtract with `{"delta": 5}`; refused below zero |
| POST | `/users` | admin | Create a user |
| GET | `/users` | admin | List users (never includes password hashes) |
| PATCH | `/users/{user_id}` | admin | Change `status`, `role`, `branch_id` or `password` |

Notes:

- `item_id` is the id of a stock row, `prod_id` is the catalog's product id. Both
  appear in stock responses.
- Prefer `adjust` for deliveries and sales, and `PUT` for stock-takes.
- Common users need a `branch_id`; admins must not have one. To promote a user,
  send `{"role": "admin", "branch_id": null}`.
- To move a user to another branch, send `{"branch_id": 2}`. To reset a
  password, send `{"password": "new-password"}` (at least 8 characters). Both can
  be sent in one request. The password is hashed and never returned. Existing
  tokens stay valid until they expire (8 hours), so also set `status` to
  `inactive` if you need to lock the user out right away.
- An admin cannot deactivate or demote their own account.
- Errors: `401` not logged in or bad credentials, `403` not allowed,
  `404` not found, `422` invalid input, `400` stock would go below zero.

The web client's addresses are listed in `allow_origins` in `api.py` (currently
`http://localhost:3000` and `http://127.0.0.1:3000`, where `Web-services/run.sh`
serves it). Add any other address the client is served from.

## Testing

With the API running:

```bash
./backoffice/DB/smoke_test.sh                        # prompts for the admin password
ADMIN_PASSWORD=... ./backoffice/DB/smoke_test.sh
BASE=http://host:8000 ./backoffice/DB/smoke_test.sh
```

It runs around 50 curl checks and prints `PASS` or `FAIL` for each; the exit
code is non-zero if anything fails. It covers login and rejection of bad
credentials, stock changes and limits, user creation rules, branch scoping,
and deactivating, moving and reactivating users.

It needs `curl` and `python3`, and it finds the first two branches itself. It
changes one stock value and restores it. It uses one fixed test user,
`smoke_user` (set `SMOKE_USER` to rename it): the first run creates it, later
runs reset it to the first branch, active, with a new random password, and every
run leaves it deactivated. To remove it:
`DELETE FROM users WHERE name = 'smoke_user';`.

## Security notes

- **Passwords** are hashed with argon2, a modern hash with sensible defaults. A
  random salt (16 bytes) is added to each password, and three settings can be
  tuned: memory used, number of passes and number of threads. Those parameters
  are stored inside each hash, so the code can detect a hash made with old
  settings and rehash it at the next login.
- Login errors are identical for an unknown user and a wrong password, and an
  unknown user still costs a hash check, so timing does not reveal valid names.
- Secrets live in `.env` and the environment only. `.env` must be in `.gitignore`.
- Use HTTPS in production, since passwords and tokens travel in requests, and
  restrict CORS to your real front-end origin.

## Project layout

```
backoffice/DB/
  api.py            FastAPI app: all endpoints
  api_funcs.py      product catalog access, name cache, stock sync
  admin.py          password hashing and authentication
  auth.py           token creation, current_user and admin_only checks
  database.py       database engine and per-request session
  models.py         tables: users, branches, stock
  setup.py          initialise or top up the database (re-runnable)
  run.sh            start the API
  smoke_test.sh     end-to-end checks with curl
```

The Python packages are listed in `requirements.txt` in the project root, and
local secrets live in `.env` there too (not committed).

## Troubleshooting

| Message | Cause and fix |
|---|---|
| `DATABASE_URL is not set` | `.env` is missing, misnamed, or not in the project root. Check with `ls -a` there |
| `Unknown database 'hbntory'` | Run `python3 backoffice/DB/setup.py` before starting the API |
| `Access denied` while creating the database | Grant your MySQL user rights: `GRANT ALL ON hbntory.* TO 'user'@'localhost';` (as root) |
| Every product shows `(removed from catalog)` | The Product API is unreachable. Start it and check `PRODUCT_API_URL` |
| Smoke test: `Branch N has no stock rows` | Run `python3 backoffice/DB/setup.py` again |
| Smoke test: `command not found` on lines like `BASE = ...` | An editor formatter rewrote the script as Python. Restore the file and turn off format-on-save for shell scripts |

## Known limits

- Tables are created with `create_all`, which never alters existing tables. After
  changing `models.py`, recreate the development database (or adopt Alembic).
- There is no delete endpoint; deactivate users instead. Users cannot change their
  own password yet (an admin does it with `PATCH /users/{user_id}`).
  `python3 backoffice/DB/setup.py --reset-admin-password` recovers a lost admin
  password.
- Product names need the catalog to be reachable at least once. Without it, stock
  still loads but names cannot be shown.