from contextlib import asynccontextmanager
import contextlib
import asyncio
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.core.db import init_db, SessionLocal
from app.api.routes.health import router as health_router
from app.api.routes.account_linking import router as account_linking_router
from app.api.routes.oauth import router as oauth_router
from app.api.routes.resources import router as resources_router
from app.api.routes.strava import router as strava_router
from app.models.user import User
from app.services.authlib_client import refresh_user_token_async

REFRESH_INTERVAL_SECONDS = 300  # every 5 minutes
REFRESH_LEEWAY_SECONDS = 15 * 60  # refresh if expiring within 15 minutes

# Ensure basic logging is configured
logging.basicConfig(level=logging.INFO, format="%(levelname)s:  %(name)s - %(message)s")

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.propagate = True


async def token_refresh_loop() -> None:
    try:
        logger.info("Token refresh loop started")
        count = 0
        while True:
            count += 1
            logger.info("Starting iteration #%s at %s", count, datetime.now().isoformat())
            
            # Restore original token refresh functionality
            db = SessionLocal()
            try:
                now = datetime.now(tz=timezone.utc)
                users = db.query(User).filter(User.provider == "strava").all()
                logger.info("Found %s Strava users", len(users))
                
                for user in users:
                    logger.info("Checking user %s", user.email)
                    needs_refresh = False
                    if user.expires_at is None and user.refresh_token:
                        needs_refresh = True
                    elif user.expires_at is not None:
                        # Ensure both datetimes are timezone-aware before comparing
                        user_expires_at = user.expires_at
                        if user_expires_at.tzinfo is None:
                            # Convert naive datetime to aware with UTC
                            user_expires_at = user_expires_at.replace(tzinfo=timezone.utc)
                        
                        delta = user_expires_at - now
                        logger.debug("User %s expires in %s seconds", user.email, delta.total_seconds())
                        if delta.total_seconds() <= REFRESH_LEEWAY_SECONDS:
                            needs_refresh = True
                    
                    logger.debug("User %s needs_refresh=%s", user.email, needs_refresh)
                    
                    if needs_refresh:
                        try:
                            logger.info("Refreshing token for user %s", user.email)
                            await refresh_user_token_async(db, user)
                            logger.info("Token refreshed for user %s", user.email)
                        except Exception as e:
                            db.rollback()
                            logger.exception("Failed to refresh token for user %s: %s", user.email, e)
            finally:
                db.close()
                
            logger.info("Token refresh sweep completed; sleeping %ss", REFRESH_INTERVAL_SECONDS)
            await asyncio.sleep(REFRESH_INTERVAL_SECONDS)
    except asyncio.CancelledError:
        logger.info("Token refresh loop cancelled; shutting down")
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables at startup
    init_db()
    
    # Log task start
    logger.info("About to start token refresh loop task")
    
    # Create task with error handling
    async def protected_token_refresh():
        try:
            await token_refresh_loop()
        except Exception as e:
            logger.exception("CRITICAL ERROR in token_refresh_loop: %s", e)
    
    task = asyncio.create_task(protected_token_refresh())
    logger.info("Token refresh loop task created: %r", task)
    
    yield
    
    logger.info("Cancelling token refresh task")
    task.cancel()
    with contextlib.suppress(Exception):
        await task
    logger.info("Token refresh loop task stopped")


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
app.include_router(strava_router, prefix="/strava", tags=["strava"]) 
