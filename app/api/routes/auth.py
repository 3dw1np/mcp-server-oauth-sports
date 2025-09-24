from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import HTMLResponse

from app.schemas.auth import Token

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
async def login_page() -> HTMLResponse:
    # Simple HTML page offering a Strava connect button and a fallback username/password form
    html = """
    <!doctype html>
    <html lang=\"en\">
    <head>
      <meta charset=\"utf-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      <title>Login | Strava OAuth</title>
      <style>
        body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; }
        .container { max-width: 560px; margin: 6rem auto; padding: 2rem; background: #111827; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,.4); }
        h1 { margin-top: 0; font-size: 1.75rem; }
        .actions { display: flex; gap: 1rem; flex-wrap: wrap; margin: 1.5rem 0; }
        .btn { appearance: none; border: 0; border-radius: 10px; padding: .9rem 1.2rem; font-weight: 600; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: .6rem; }
        .btn-strava { background: #fc4c02; color: #fff; }
        .btn-primary { background: #2563eb; color: #fff; }
        .field { display: grid; gap: .4rem; margin: .9rem 0; }
        label { color: #cbd5e1; font-size: .95rem; }
        input { background: #0b1220; border: 1px solid #1f2937; color: #e5e7eb; border-radius: 8px; padding: .75rem .9rem; }
        .muted { color: #94a3b8; font-size: .9rem; }
      </style>
    </head>
    <body>
      <div class=\"container\"> 
        <h1>Welcome</h1>
        <p class=\"muted\">Connect your Strava account or sign in with a demo form.</p>
        <div class=\"actions\">
          <a class=\"btn btn-strava\" href=\"/oauth/authorize\">🏃 Connect with Strava</a>
        </div>
        <form method=\"post\" action=\"/auth/login\"> 
          <div class=\"field\">
            <label for=\"username\">Username</label>
            <input id=\"username\" name=\"username\" type=\"text\" placeholder=\"demo@example.com\" required />
          </div>
          <div class=\"field\">
            <label for=\"password\">Password</label>
            <input id=\"password\" name=\"password\" type=\"password\" placeholder=\"••••••••\" required />
          </div>
          <div class=\"actions\">
            <button class=\"btn btn-primary\" type=\"submit\">Sign in</button>
          </div>
          <p class=\"muted\">This demo form accepts any credentials and returns a static token.</p>
        </form>
      </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()) -> Token:
    # For bootstrap only: any username/password returns a static token
    return Token(access_token="testtoken", token_type="bearer")
