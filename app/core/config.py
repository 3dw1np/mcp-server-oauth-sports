import os
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

STRAVA_CLIENT_ID: str | None = os.getenv("STRAVA_CLIENT_ID")
STRAVA_CLIENT_SECRET: str | None = os.getenv("STRAVA_CLIENT_SECRET")
STRAVA_REDIRECT_URI: str | None = os.getenv("STRAVA_REDIRECT_URI")

DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./database.db")
