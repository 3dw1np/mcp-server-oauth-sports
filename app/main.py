from contextlib import asynccontextmanager
import contextlib
import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, List

from fastapi import FastAPI, Query, Path, Depends
from fastapi_mcp import FastApiMCP
from fastapi.middleware.cors import CORSMiddleware

from app.core.db import init_db, SessionLocal
# MCP resources are no longer needed as FastApiMCP converts FastAPI endpoints automatically
from app.core.mcp_config import get_mcp_config
from app.api.routes.health import router as health_router
from app.api.routes.account_linking import router as account_linking_router
from app.api.routes.oauth import router as oauth_router
from app.api.routes.strava import router as strava_router
from app.models.user import User
from app.services.authlib_client import refresh_user_token_async
from app.services.strava_client import (
    get_recent_activities as svc_get_recent_activities,
    get_activity as svc_get_activity,
    get_athlete as svc_get_athlete,
)
from app.schemas.strava import StravaActivity, StravaAthlete

import uvicorn
import logging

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


# Get MCP configuration
mcp_config = get_mcp_config()

# Create FastAPI app with detailed OpenAPI metadata
app = FastAPI(
    title=f"Strava OAuth API - {mcp_config.name}",
    description="API for Strava OAuth integration with MCP support",
    version=mcp_config.version,
    lifespan=lifespan,
    openapi_tags=[
        {"name": "strava", "description": "Strava data endpoints"},
        {"name": "activities", "description": "Endpoints for accessing Strava activities"},
        {"name": "athlete", "description": "Endpoints for accessing Strava athlete data"},
        {"name": "health", "description": "Health check endpoint"},
        {"name": "oauth", "description": "OAuth authentication endpoints"},
        {"name": "account-linking", "description": "Account linking endpoints"}
    ],
    docs_url="/docs",
    redoc_url="/redoc"
)

# Note: FastApiMCP instance will be created after endpoints are defined

# Bind concrete read functions for MCP resources
def _get_active_strava_user():
    db = SessionLocal()
    try:
        user = (
            db.query(User)
            .filter(User.provider == "strava")
            .filter(User.access_token.isnot(None))
            .order_by(User.id.asc())
            .first()
        )
        if not user:
            raise RuntimeError("No active Strava user found. Connect a Strava account first.")
        return db, user
    except Exception:
        db.close()
        raise


async def _read_strava_activities(limit: int = 10):
    db, user = _get_active_strava_user()
    try:
        items = await svc_get_recent_activities(db, user, limit=limit)
        return {"items": items, "total": len(items), "limit": limit, "offset": 0}
    finally:
        db.close()


async def _read_strava_activity(activity_id: int):
    db, user = _get_active_strava_user()
    try:
        return await svc_get_activity(db, user, activity_id=activity_id)
    finally:
        db.close()


async def _read_strava_athlete():
    db, user = _get_active_strava_user()
    try:
        return await svc_get_athlete(db, user)
    finally:
        db.close()

# Response models are already imported at the top of the file

# Create FastAPI endpoints for MCP resources with explicit response models
@app.get(
    "/strava/activities",
    operation_id="read_strava_activities",
    tags=["strava", "activities"], 
    summary="Get Strava activities", 
    description="Returns a collection of Strava activities",
    response_model=Dict[str, Any]  # Using Dict for the collection response
)
async def read_strava_activities(limit: int = 10):
    return await _read_strava_activities(limit=limit)

@app.get(
    "/strava/activities/{activity_id}",
    operation_id="read_strava_activity",
    tags=["strava", "activities"], 
    summary="Get Strava activity", 
    description="Returns details for a specific Strava activity",
    response_model=StravaActivity
)
async def read_strava_activity(activity_id: int):
    return await _read_strava_activity(activity_id=activity_id)

@app.get(
    "/strava/athlete",
    operation_id="read_strava_athlete",
    tags=["strava", "athlete"], 
    summary="Get Strava athlete", 
    description="Returns the Strava athlete profile",
    response_model=StravaAthlete
)
async def read_strava_athlete():
    return await _read_strava_athlete()

# Add a simple test endpoint to verify MCP is working
@app.get(
    "/test",
    operation_id="test_endpoint",
    tags=["test"],
    summary="Test endpoint",
    description="Simple test endpoint to verify MCP integration"
)
async def test_endpoint():
    return {"message": "Hello from MCP!", "status": "working"}

# Create FastApiMCP instance AFTER endpoints are defined
mcp = FastApiMCP(
    app, 
    name=f"mcp-{mcp_config.name}",
    description=mcp_config.description,
    # Don't filter anything - include all endpoints
    # include_operations=["read_strava_activities", "read_strava_activity", "read_strava_athlete", "test_endpoint"],
    # Include detailed schema information
    describe_full_response_schema=True,
    # Forward authorization headers
    headers=["authorization"]
)

# Set up more detailed logging for MCP
logging.getLogger("fastapi_mcp").setLevel(logging.DEBUG)
logging.getLogger("mcp").setLevel(logging.DEBUG)

# Log available routes before mounting
logger.info("Available FastAPI routes before MCP mounting:")
for route in app.routes:
    logger.info(f"Route: {route.path}, methods: {route.methods if hasattr(route, 'methods') else 'N/A'}")

# Verify FastApiMCP tool generation
logger.info(f"FastApiMCP successfully created with tools for MCP integration")

# Mount the MCP server directly to the FastAPI app
logger.info("Mounting MCP HTTP transport...")
mcp.mount_http()  # For HTTP transport

# Log available routes after mounting
logger.info("Available FastAPI routes after MCP mounting:")
for route in app.routes:
    logger.info(f"Route: {route.path}, methods: {route.methods if hasattr(route, 'methods') else 'N/A'}")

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
app.include_router(strava_router, prefix="/strava", tags=["strava"]) 

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
