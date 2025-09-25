from fastmcp.resources import FunctionResource
from app.schemas.strava import StravaActivity, StravaAthlete


# Define MCP resources
def _unbound(*args, **kwargs):  # placeholder; will be replaced in main.py
    raise NotImplementedError("Resource function not bound")

STRAVA_ACTIVITIES_RESOURCE = FunctionResource.from_function(
    fn=_unbound,
    uri="resource://data/strava/activities",
    description="Collection of Strava activities",
    mime_type="application/json",
    tags={"strava", "activities"},
    meta={"schema": StravaActivity.model_json_schema()},
)

STRAVA_ACTIVITY_RESOURCE = FunctionResource.from_function(
    fn=_unbound,
    uri="resource://data/strava/activities/{activity_id}",
    description="Individual Strava activity",
    mime_type="application/json",
    tags={"strava", "activities"},
    meta={"schema": StravaActivity.model_json_schema()},
)

STRAVA_ATHLETE_RESOURCE = FunctionResource.from_function(
    fn=_unbound,
    uri="resource://data/strava/athlete",
    description="Strava athlete profile",
    mime_type="application/json",
    tags={"strava", "athlete"},
    meta={"schema": StravaAthlete.model_json_schema()},
)

# List of all resources to register
MCP_RESOURCES = [
    STRAVA_ACTIVITIES_RESOURCE,
    STRAVA_ACTIVITY_RESOURCE,
    STRAVA_ATHLETE_RESOURCE
]
