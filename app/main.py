from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.db import init_db
from app.api.routes.health import router as health_router
from app.api.routes.account_linking import router as account_linking_router
from app.api.routes.oauth import router as oauth_router
from app.api.routes.resources import router as resources_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables at startup
    init_db()
    yield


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
