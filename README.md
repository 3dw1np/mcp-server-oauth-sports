# Strava OAuth FastAPI Backend

A modern FastAPI backend for OAuth2 account linking (e.g., Strava) using a local SQLite database, Authlib for OAuth, and an in-process asyncio task for background token refresh.

## Features

- FastAPI with modular project structure
- SQLite via SQLAlchemy 2.0
- OAuth2 flow with Authlib (AsyncOAuth2Client)
- Background token refresh with an asyncio loop (in-process)
- Dependency-injected DB sessions
- Automatic table creation on startup
- Interactive docs at `/docs` and `/redoc`

## Project Structure

```
app/
  api/
    deps.py
    routes/
      health.py
      oauth.py
      resources.py
  core/
    config.py
    db.py
  models/
    user.py
  schemas/
    auth.py
    user.py
  services/
    authlib_client.py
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

5. Background token refresh

   - The app starts an asyncio task in `app/main.py` that every 5 minutes checks Strava users and refreshes tokens expiring within 15 minutes.
   - This is suitable for local development and single-process deployments. For multi-worker production setups, consider a distributed scheduler.

## Usage

- Health check: `GET /health`
- OAuth flow:
  - `GET /oauth/authorize` returns the Strava authorize URL
  - After redirect, `GET /oauth/callback?code=...` exchanges the code using Authlib and persists tokens and athlete info
- Sample resources:
  - `GET /resources/me` returns the first user (for demo/testing)

## Notes

- Token persistence fields on `User` include: `access_token`, `refresh_token`, `expires_at`, and timestamps.
- If you change the DB model, use migrations (e.g., Alembic) or drop/recreate your SQLite DB during development.
- Follow FastAPI best practices for expanding routes, services, and models.
