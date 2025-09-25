from typing import Optional
from pydantic import BaseModel, Field


class StravaActivity(BaseModel):
    """Strava activity model for MCP resources."""
    id: int = Field(..., description="The unique identifier of the activity")
    name: str = Field(..., description="The name of the activity")
    distance: float = Field(..., description="The activity's distance, in meters")
    moving_time: int = Field(..., description="The activity's moving time, in seconds")
    elapsed_time: int = Field(..., description="The activity's elapsed time, in seconds")
    total_elevation_gain: float = Field(..., description="The activity's total elevation gain, in meters")
    type: str = Field(..., description="The activity type (Run, Ride, Swim, etc.)")
    sport_type: Optional[str] = Field(None, description="The sport type")
    start_date: str = Field(..., description="The time at which the activity was started in ISO 8601 format")
    start_date_local: str = Field(..., description="The time at which the activity was started in the local timezone")
    timezone: str = Field(..., description="The timezone of the activity")
    average_speed: float = Field(..., description="The activity's average speed, in meters per second")
    max_speed: float = Field(..., description="The activity's max speed, in meters per second")
    average_heartrate: Optional[float] = Field(None, description="The activity's average heart rate, in beats per minute")
    max_heartrate: Optional[float] = Field(None, description="The activity's max heart rate, in beats per minute")
    
    class Config:
        schema_extra = {
            "example": {
                "id": 123456789,
                "name": "Morning Run",
                "distance": 5000,
                "moving_time": 1800,
                "elapsed_time": 1900,
                "total_elevation_gain": 50,
                "type": "Run",
                "sport_type": "Run",
                "start_date": "2023-01-01T08:00:00Z",
                "start_date_local": "2023-01-01T09:00:00Z",
                "timezone": "Europe/Paris",
                "average_speed": 2.78,
                "max_speed": 3.5,
                "average_heartrate": 145,
                "max_heartrate": 165
            }
        }


class StravaAthlete(BaseModel):
    """Strava athlete model for MCP resources."""
    id: int = Field(..., description="The unique identifier of the athlete")
    firstname: str = Field(..., description="The athlete's first name")
    lastname: str = Field(..., description="The athlete's last name")
    username: Optional[str] = Field(None, description="The athlete's username")
    city: Optional[str] = Field(None, description="The athlete's city")
    country: Optional[str] = Field(None, description="The athlete's country")
    profile: Optional[str] = Field(None, description="URL to a profile picture")
    
    class Config:
        schema_extra = {
            "example": {
                "id": 123456,
                "firstname": "John",
                "lastname": "Doe",
                "username": "johndoe",
                "city": "San Francisco",
                "country": "United States",
                "profile": "https://example.com/profile.jpg"
            }
        }
