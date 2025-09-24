# Strava OAuth FastAPI Backend

A modern FastAPI backend scaffold for OAuth2 account linking (e.g., Strava) using a local SQLite database.

## Features

- FastAPI with modular project structure
- SQLite via SQLAlchemy 2.0
- OAuth2 flow scaffold with httpx (mocked token exchange)
- Dependency-injected DB sessions and auth
- Automatic table creation on startup
- Interactive docs at /docs and /redoc

## Project Structure

```
app/
  api/
    deps.py
    routes/
      auth.py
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
    oauth_service.py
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
     .venv\\Scripts\\Activate.ps1
     ```

2. Install dependencies

   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment

   - Copy `.env.example` to `.env` and fill in values
   - Ensure `DATABASE_URL` is `sqlite:///./database.db` for a local file DB

4. Run the app

   ```bash
   uvicorn app.main:app --reload
   ```

   The SQLite database file `database.db` will be created automatically on first run.

## Usage

- Health check: `GET /health`
- Strava Login page: `GET /auth/login` (HTML page with "Connect with Strava" and demo form)
- Login (bootstrap token): `POST /auth/login` with form fields `username`, `password` returns `{ "access_token": "testtoken" }`
- Protected route: `GET /me` with header `Authorization: Bearer testtoken`
- OAuth flow (mocked):
  - `GET /oauth/authorize` returns a provider authorize URL
  - After redirect, `GET /oauth/callback?code=...` exchanges the code (mocked) and returns tokens

## Notes

- Replace the mocked token exchange in `app/services/oauth_service.py` with a real call to the provider.
- Replace the static token logic in `app/api/deps.py` with proper token verification and persistence.
- Follow FastAPI community best practices for expanding routes, services, and models.
