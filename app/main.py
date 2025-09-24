from contextlib import asynccontextmanager
import contextlib
import asyncio
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.db import init_db, SessionLocal
from app.api.routes.health import router as health_router
from app.api.routes.account_linking import router as account_linking_router
from app.api.routes.oauth import router as oauth_router
from app.api.routes.resources import router as resources_router
from app.models.user import User
from app.services.authlib_client import refresh_user_token_async

REFRESH_INTERVAL_SECONDS = 300  # every 5 minutes
REFRESH_LEEWAY_SECONDS = 15 * 60  # refresh if expiring within 15 minutes


async def token_refresh_loop() -> None:
    try:
        while True:
            db = SessionLocal()
            try:
                now = datetime.now(tz=timezone.utc)
                users = db.query(User).filter(User.provider == "strava").all()
                for user in users:
                    needs_refresh = False
                    if user.expires_at is None and user.refresh_token:
                        needs_refresh = True
                    elif user.expires_at is not None:
                        delta = user.expires_at - now
                        if delta.total_seconds() <= REFRESH_LEEWAY_SECONDS:
                            needs_refresh = True
                    if needs_refresh:
                        try:
                            await refresh_user_token_async(db, user)
                        except Exception:
                            db.rollback()
            finally:
                db.close()
            await asyncio.sleep(REFRESH_INTERVAL_SECONDS)
    except asyncio.CancelledError:
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables at startup
    init_db()
    task = asyncio.create_task(token_refresh_loop())
    yield
    task.cancel()
    with contextlib.suppress(Exception):
        await task


app = FastAPI(title="MCP Server OAuth Sports", version="0.1.0", lifespan=lifespan)

# CORS (adjust origins as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router, tags=["health"]) 
app.include_router(account_linking_router, prefix="/account-linking", tags=["account-linking"]) 
app.include_router(oauth_router, prefix="/oauth", tags=["oauth"]) 
app.include_router(resources_router, tags=["resources"]) 
