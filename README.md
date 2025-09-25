# Strava OAuth FastAPI with FastMCP Backend

A modern FastAPI backend with FastMCP integration for OAuth2 account linking (e.g., Strava) using a local SQLite database, Authlib for OAuth, and an in-process asyncio task for background token refresh. This server implements the MCP (Model Context Protocol) for seamless integration with AI assistants and other MCP clients.

## Features

- FastAPI with FastMCP integration for modular project structure
- MCP resource registry and configuration
- SQLite via SQLAlchemy 2.0
- OAuth2 flow with Authlib (AsyncOAuth2Client)
- Background token refresh with an asyncio loop (in-process)
- Dependency-injected DB sessions
- Automatic table creation on startup
- Interactive docs at `/docs` and `/redoc`
- MCP-compatible resource endpoints

## Project Structure

```
app/
  api/
    routes/
      account_linking.py
      health.py
      oauth.py
      strava.py
  core/
    app_config.py
    db.py
    mcp_config.py
    mcp_resources.py
  models/
    user.py
  schemas/
    strava.py
    user.py
  services/
    authlib_client.py
    strava_client.py
    user_service.py
  main.py
```

## Setup

1. Create and activate a virtual environment

   - macOS/Linux (bash/zsh)
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

   - Windows (PowerShell)
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```

2. Install dependencies

   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment

   - Copy `.env.example` to `.env` and fill in values
   - Ensure `DATABASE_URL` is `sqlite:///./database.db` for a local file DB (default)
   - Required Strava vars: `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, `STRAVA_REDIRECT_URI`

4. Run the app

   ```bash
   uvicorn app.main:app --reload
   ```

   The SQLite database file `database.db` will be created automatically on first run.

5. Test the MCP Integration

   You can test the MCP server using the MCP Inspector:
   
   - Install the MCP Inspector: `npm install -g @modelcontextprotocol/inspector`
   - Run the inspector: `mcp-inspector`
   - Connect to your server using the URL: `http://localhost:8000/mcp`
   - You should see the available MCP tools: `read_strava_activities`, `read_strava_activity`, `read_strava_athlete`, and `test_endpoint`

6. Background token refresh

   - The app starts an asyncio task in `app/main.py` that every 5 minutes checks Strava users and refreshes tokens expiring within 15 minutes.
   - This is suitable for local development and single-process deployments. For multi-worker production setups, consider a distributed scheduler.

## Usage

- Health check: `GET /health`
- OAuth flow:
  - `GET /oauth/authorize` returns the Strava authorize URL
  - After redirect, `GET /oauth/callback?code=...` exchanges the code using Authlib and persists tokens and athlete info

### MCP Integration

The FastAPI endpoints are automatically converted to MCP tools through the FastApiMCP integration:

- **MCP Endpoint**: `http://localhost:8000/mcp` - Main MCP server endpoint
- **Testing**: Use the MCP Inspector to test the integration (see setup instructions above)

#### Available MCP Tools

The following tools are automatically generated from FastAPI endpoints:

1. **read_strava_activities** - Get a collection of Strava activities
   - Parameters: `limit` (optional, default: 10)
   - Returns: List of activities with metadata

2. **read_strava_activity** - Get details for a specific Strava activity
   - Parameters: `activity_id` (required)
   - Returns: Detailed activity information

3. **read_strava_athlete** - Get the Strava athlete profile
   - Parameters: None
   - Returns: Athlete profile information

4. **test_endpoint** - Simple test endpoint for MCP verification
   - Parameters: None
   - Returns: Test message confirming MCP integration

#### Testing MCP Tools

Once connected via MCP Inspector:
1. First, test the `test_endpoint` to verify the connection
2. Use OAuth flow to connect a Strava account (see OAuth section above)
3. Test the Strava endpoints: `read_strava_athlete`, `read_strava_activities`, etc.

**Note**: Strava endpoints require an authenticated user. Complete the OAuth flow first before testing Strava-related tools.

## SQLite quick commands

The default DB is a local SQLite file at `database.db` in the project root.

Open the database:

```bash
sqlite3 database.db
```

Inside the `sqlite3` prompt:

- List tables
  ```sql
  .tables
  ```

- Show the schema for the `users` table
  ```sql
  .schema users
  ```

- Preview rows from `users`
  ```sql
  SELECT id, email, provider, expires_at, created_at, updated_at FROM users LIMIT 10;
  ```

- Drop the `users` table (careful: destructive)
  ```sql
  DROP TABLE IF EXISTS users;
  ```

- Quit sqlite3
  ```sql
  .quit
  ```

Non-interactive CLI examples (one-liners):

```bash
# List tables
sqlite3 database.db '.tables'

# Show users schema
sqlite3 database.db '.schema users'

# Preview a few rows
sqlite3 -header -column database.db "SELECT id, email, provider, expires_at, created_at, updated_at FROM users LIMIT 10;"

# Drop users table (destructive!)
sqlite3 database.db "DROP TABLE IF EXISTS users;"
```

### Simulate a token near expiration

To trigger the background refresh without waiting, you can set `expires_at` to NULL for a user who has a `refresh_token`. The loop in `app/main.py` treats `expires_at IS NULL AND refresh_token IS NOT NULL` as needing a refresh.

Replace the email below with an existing Strava-linked user in your DB:

```bash
# Force token refresh by making expires_at NULL (requires refresh_token to be present)
sqlite3 database.db "UPDATE users SET expires_at = NULL WHERE email = 'your_user@example.com';"

# Alternatively, set expires_at to 30 seconds from now (also triggers near-expiration)
sqlite3 database.db "UPDATE users SET expires_at = datetime('now', '+30 seconds') WHERE email = 'your_user@example.com';"

# Verify
sqlite3 -header -column database.db "SELECT email, expires_at, refresh_token FROM users WHERE email = 'your_user@example.com';"
```

## Notes

- Token persistence fields on `User` include: `access_token`, `refresh_token`, `expires_at`, and timestamps.
- If you change the DB model, use migrations (e.g., Alembic) or drop/recreate your SQLite DB during development.
- Follow FastAPI best practices for expanding routes, services, and models.

## FastAPI with FastMCP Integration

This server uses FastAPI with FastMCP integration to support the MCP protocol. Key components include:

1. **FastAPI App**: The main application uses `FastAPI` as the base framework.
2. **FastMCP Integration**: The `FastApiMCP` class is used to add MCP capabilities to the FastAPI app.
3. **API Endpoints**: Regular FastAPI endpoints are defined and automatically converted to MCP tools.
4. **MCP Configuration**: Server capabilities and metadata are defined in `app/core/mcp_config.py`.
5. **Resource Models**: Pydantic models for Strava activities and athlete profiles are defined in `app/schemas/strava.py`.

To interact with this server as an MCP client:

1. Connect to the MCP server at `http://localhost:8000/mcp`.
2. The MCP protocol handles tool discovery automatically.
3. Access Strava data through the available MCP tools.
4. Authentication is handled via OAuth2 as before.

### Troubleshooting MCP Integration

If you encounter issues with the MCP integration, here are some common problems and solutions:

#### Error: No tools returned

This error occurs when the MCP server doesn't properly register any tools. To fix this:

1. **Most Important**: Create the FastApiMCP instance AFTER defining all your FastAPI endpoints. FastApiMCP needs to analyze existing routes when it's created.
2. Add `operation_id` parameters to your FastAPI endpoints for better tool identification.
3. Add descriptive metadata to your endpoints using `summary` and `description` parameters.
4. Use response models (Pydantic models) to provide better schema information.
5. Check that your endpoints are returning valid responses.

#### Testing MCP Endpoints

You can test if your MCP server is working correctly by:

1. Using the MCP Inspector (recommended): Connect to `http://localhost:8000/mcp`
2. Checking server logs for tool registration messages
3. Verifying that the `/mcp` endpoint responds to MCP protocol requests

If the MCP Inspector shows no tools, check the configuration of your FastAPI endpoints and FastApiMCP initialization.
