# HBntory — Web Services

The Web Services directory contains the browser-based interface for HBntory, a collaborative inventory management project developed at Holberton. It provides an internal workspace for staff and administrators, as well as a public AI-powered inventory assistant.

The frontend is built with HTML, CSS and vanilla JavaScript. It communicates with the backoffice REST API and AI Query Service using the browser's Fetch API. The frontend does not connect directly to the database or the MCP server.

## Features

### Public inventory assistant

- Ask natural-language questions about products, stock quantities and branch availability without an account.
- View previous questions and responses in a scrollable chat interface.
- Receive loading indicators and feedback when a request fails.
- Prevent overlapping queries while an answer is being retrieved.

### Staff workspace (`common` role)

- Sign in and view the assigned branch, username and account role.
- View and search the branch's product inventory.
- Check current stock quantities, add stock and remove stock.
- Refresh inventory after successful stock adjustments.

### Administration workspace (`admin` role)

- View and search registered user accounts, roles, branches and account statuses.
- Create staff accounts and assign them to a branch.
- Change existing users' passwords and branch assignments.
- Activate or deactivate accounts.

New and replacement passwords must contain at least eight characters.

## Requirements

- Python 3 to serve the static web files during local development.
- A modern web browser with JavaScript enabled.
- The HBntory backend services running and configured for the operations being tested.

No Node.js, frontend framework or separate frontend package installation is required.

## Running the website

From the root of the HBntory repository:

```bash
bash Web-services/run.sh
```

The script starts a local HTTP server on port 3000. Open:

```text
http://127.0.0.1:3000/
```

Choose **Launch Assistant** for the public chat or **Staff Login** for the authenticated workspace.

The frontend server only serves HTML, CSS, JavaScript and image files. It does not start the database, product API or AI service. Start those services separately according to their respective setup instructions.

## Service connections

| Service | Default local address | Purpose |
| --- | --- | --- |
| Web Services | `http://127.0.0.1:3000` | Serves the browser interface |
| Backoffice REST API | `http://localhost:8000` | Authentication, accounts and branch inventory |
| AI Query Service | `http://127.0.0.1:5002` | Public inventory questions |
| External Product API | `http://localhost:5001` | Product catalogue used by the backend services |

The backoffice and AI services use the inventory database; the AI service also starts the MCP server when processing questions. The product API and MCP tools are not called directly by the browser.

See the [Backoffice README](../backoffice/DB/README.md) and [MCP and AI Query Service README](../product_mcp_server/README.md) for backend installation, environment variables and startup instructions.

Both backend APIs allow the local frontend origins `http://localhost:3000` and `http://127.0.0.1:3000`. If changing the frontend or API ports, update the relevant JavaScript endpoint URLs and backend CORS configuration as appropriate.

## Authentication and communication

Staff login sends form-encoded credentials to the backoffice API. After authentication, the frontend retrieves the user's account information, stores the access token in `sessionStorage` and redirects to the workspace appropriate for their role.

Authenticated requests use the `Authorization: Bearer <token>` header. The staff and admin pages verify the current user's role when opened. Access restrictions and password validation are enforced by the backend; frontend checks provide navigation and usability, rather than replacing server-side authorization.

Logging out removes the token from the browser session and returns the user to the login page.

The primary endpoints used by the web interface are:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/auth/login` | Authenticate staff |
| GET | `/me` | Retrieve the authenticated account |
| GET | `/branches` | Retrieve accessible branches |
| GET | `/branches/{branch_id}/stock` | Retrieve branch inventory |
| POST | `/stock/{item_id}/adjust` | Add or remove stock |
| GET | `/users` | Retrieve registered users (admin) |
| POST | `/users` | Create a user (admin) |
| PATCH | `/users/{user_id}` | Update a user (admin) |
| POST | `/api/v1/query` | Retrieve an AI response (AI Query Service) |

The public assistant sends a JSON request containing the question and displays the returned answer. Chat history is maintained in the current page only; each question is sent independently to the service.

## Directory structure

```text
Web-services/
├── index.html              # Welcome page and service navigation
├── login.html              # Staff authentication
├── user.html               # Branch inventory workspace
├── admin.html              # User administration workspace
├── guest.html              # Public AI inventory assistant
├── Scripts/
│   ├── Login.js            # Authentication and role-based redirects
│   ├── User.js             # Inventory retrieval and stock adjustments
│   ├── Admin.js            # User management and REST requests
│   ├── guest.js            # AI queries, loading feedback and chat history
│   └── Visuals.js         # Shared table filtering
├── Styles/
│   ├── styles.css          # Shared styles and colour variables
│   ├── landing.css         # Homepage-specific styles
│   └── Images/             # Logos and favicon assets
├── run.sh                  # Local frontend server startup
└── README.md
```

## Frontend testing checklist

With the necessary backend services running, verify the following:

- Both homepage links navigate to the correct services.
- Valid credentials open the correct workspace; invalid credentials display an error.
- Unauthenticated users cannot remain in either staff workspace.
- Inventory and user tables populate with live data and can be searched.
- Stock can be checked and adjusted within the assigned branch.
- Administrators can create accounts, change passwords or branches, and change account status.
- Passwords shorter than eight characters are rejected during account creation and password changes.
- Logout returns the user to the login page.
- Public assistant queries return a response and display an error if the service is unavailable.

Use a test account and restore any stock quantities changed while testing.

## Troubleshooting

- **Page loads but login or inventory fails:** confirm the backoffice API is running on port 8000.
- **Product names or stock data are unavailable:** check database and External Product API connections.
- **Assistant does not respond:** confirm the AI Query Service is running on port 5002 and its environment is configured. Check `http://127.0.0.1:5002/health`.
- **API works in a terminal but not the browser:** inspect the browser's developer console and Network tab for CORS, connection or HTTP errors.
- **Changes are not appearing:** save the files, refresh the browser and confirm that the server is serving the correct directory.

## Development notes

The frontend maintains a common design through shared CSS variables, reusable classes and page-specific JavaScript. The homepage uses an additional stylesheet to keep its layout independent of the staff and guest interfaces. Form validation, loading indicators, error feedback and dynamically populated tables support interaction with the live backend services.

This project is intended for local development and demonstration. The supplied HTTP server is not a production web server. Backend credentials and API keys belong in the corresponding service environments, not in frontend source files.
