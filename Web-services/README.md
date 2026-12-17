# HBntory Web Client

The browser front end for HBntory. It is plain HTML, CSS and JavaScript: no build
step and no packages to install. Staff sign in to manage stock or users, and
anyone can ask the AI assistant about products and stock.

```
Browser (these pages, port 3000)
   ├──► Back office API   http://localhost:8000    sign-in, users, branches, stock
   └──► AI Query Service  http://127.0.0.1:5002    chat questions about products and stock
```

## Run

From the project root:

```bash
./Web-services/run.sh
```

This serves the folder with Python's built-in web server. Open
**http://localhost:3000** (`http://127.0.0.1:3000` works too).

- The back office and the AI Query Service must be running too, otherwise sign-in
  and the chat have nothing to talk to. See the [project README](../README.md#start)
  for how to start each part.

## Pages

| Page | Script | Who | What it does |
|---|---|---|---|
| `index.html` | none | anyone | Start page with links to the chat and to sign-in |
| `guest.html` | `script.js` | anyone | AI chat: sends a question to the AI Query Service and shows the answer. No sign-in needed |
| `login.html` | `Login.js` | anyone | Sign-in form. Sends admins to `admin.html` and branch users to `user.html` |
| `admin.html` | `Admin.js` | admin | Lists all users. Creates a user (name, password, branch). Changes an existing user's password, branch or status (active or inactive) |
| `user.html` | `User.js` | branch user | Shows the user's branch and its stock. Checks one product's stock. Adds or removes stock |

A branch user only ever sees and changes their own branch. Admins see every user
and branch.

## How sign-in works

- The login page sends the username and password to the back office
  (`POST /auth/login`) and then asks who the user is (`GET /me`).
- The token it gets back is kept in the browser's session storage and sent with
  every request. It is cleared on log out or when the tab is closed, and the
  server expires it after 8 hours.
- `admin.html` and `user.html` check the token when they load. With no token, an
  invalid token or the wrong role, they send the browser back to the login page.
- Any `401` answer (expired token, or a user an admin has deactivated) also sends
  the browser back to the login page.
- These page checks are for convenience. The back office enforces who can see and
  change what on the server, so editing the page cannot grant extra access.

## Accounts to try

The admin account is created by the database setup, with the password chosen
there. Running setup with `--demo-users` also creates one branch user per branch
(`holb_user`, `stone_user`) with random passwords, printed once. See the
[back office README](../backoffice/DB/README.md#initial-data).

## Addresses and ports

The service addresses are written at the top of the scripts:

| Address | Where it is set |
|---|---|
| `http://localhost:8000` (back office) | `Admin.js`, `Login.js`, `User.js` |
| `http://127.0.0.1:5002` (AI Query Service) | `script.js` |
| Port `3000` (this server) | `run.sh` |

If any of these change, update the matching allowed-origin list on the servers:
`allow_origins` in `backoffice/DB/api.py` and `origins` in
`product_mcp_server/ai_service/app.py`.

## Folder contents

```
Web-services/
├── index.html  guest.html  login.html  admin.html  user.html
├── Scripts/
│   ├── Login.js      sign-in
│   ├── Admin.js      admin page
│   ├── User.js       branch user page
│   ├── script.js     guest chat
│   └── Visuals.js    reserved for visual effects (currently empty)
├── Styles/
│   ├── styles.css    normalize.css plus the HBntory theme (colours are variables at the top)
│   └── favicon.ico, favicon.png
├── run.sh            serve this folder on port 3000
└── README.md
```

`Test.json` holds sample users and branches in the same shape the admin page
receives, which is handy for working on the layout without the back office.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Login says it cannot connect to the server | The back office is not running on port 8000. Start it with `./backoffice/DB/run.sh` |
| Requests are blocked in the browser console (CORS) | The page was opened from an address the servers do not allow. Use `http://localhost:3000` or `http://127.0.0.1:3000`, or add your address to the allowed origins (`allow_origins` in `backoffice/DB/api.py`, `origins` in `product_mcp_server/ai_service/app.py`) |
| Login says "Invalid details" | Wrong username or password, or the user has been deactivated |
| Sent back to the login page again and again | The token expired (8 hours) or the user was deactivated. Sign in again, or ask an admin |
| The chat shows no reply | The AI Query Service is not running on port 5002, or the Anthropic key is missing. See the [AI service README](../product_mcp_server/README.md) |
| Product names show `(removed from catalog)` | The Product API (port 5001) is not running. Stock quantities still load |
| Tables are empty or pages fail to load data | The database is stopped or the back office cannot reach it. See the [back office README](../backoffice/DB/README.md#troubleshooting) |
