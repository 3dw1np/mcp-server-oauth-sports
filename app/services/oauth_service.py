from typing import Any, Dict

import httpx


async def exchange_code_for_token(
    *, code: str, client_id: str, client_secret: str, redirect_uri: str
) -> Dict[str, Any]:
    # Placeholder implementation for Strava token exchange.
    # In production, call the real Strava token endpoint
    # https://www.strava.com/oauth/token
    async with httpx.AsyncClient(timeout=20) as client:
        # This is a mocked response for bootstrap
        # resp = await client.post(
        #     "https://www.strava.com/oauth/token",
        #     data={
        #         "client_id": client_id,
        #         "client_secret": client_secret,
        #         "code": code,
        #         "grant_type": "authorization_code",
        #         "redirect_uri": redirect_uri,
        #     },
        # )
        # resp.raise_for_status()
        # return resp.json()
        return {
            "access_token": "mock_access_token",
            "refresh_token": "mock_refresh_token",
            "token_type": "Bearer",
            "expires_in": 21600,
            "athlete": {"id": 12345, "username": "demo"},
        }
