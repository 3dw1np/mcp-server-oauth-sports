from typing import Any, Dict

import httpx
import logging

logger = logging.getLogger(__name__)


async def exchange_code_for_token(
    *, code: str, client_id: str, client_secret: str, redirect_uri: str
) -> Dict[str, Any]:
    async with httpx.AsyncClient(timeout=20) as client:
        try:
            resp = await client.post(
                "https://www.strava.com/oauth/token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri,
                },
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            req = e.request
            res = e.response
            status = res.status_code if res is not None else None
            body_text = res.text if res is not None else ""
            headers = dict(res.headers) if res is not None else {}
            logger.error(
                "Strava token exchange failed",
                extra={
                    "request_method": getattr(req, "method", None),
                    "request_url": str(getattr(req, "url", "")),
                    "status_code": status,
                    "response_text": body_text,
                    "response_headers": headers,
                },
            )
            # Re-raise with enriched message while preserving original request/response
            raise httpx.HTTPStatusError(
                f"HTTP {status} error from Strava token endpoint: {body_text}",
                request=req,
                response=res,
            ) from e
        except httpx.RequestError as e:
            logger.error(
                "Strava token exchange network error",
                extra={
                    "error": str(e),
                    "request_url": str(getattr(e, "request", None).url) if getattr(e, "request", None) else None,
                },
            )
            raise
