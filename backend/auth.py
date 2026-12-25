"""Firebase ID token verification and a per-user daily rate limit."""
import threading
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

import config

_request = google_requests.Request()


def verify_token(token: str) -> str:
    """Return the Firebase uid for a valid ID token, else raise ValueError."""
    claims = id_token.verify_firebase_token(token, _request, audience=config.FIREBASE_PROJECT_ID)
    if not claims or claims.get("iss") != f"https://securetoken.google.com/{config.FIREBASE_PROJECT_ID}":
        raise ValueError("bad token")
    return claims["sub"]


def current_user(authorization: str | None = Header(default=None)) -> str:
    """FastAPI dependency: the uid from the Bearer token or a 401."""
    if not config.FIREBASE_PROJECT_ID:
        raise HTTPException(503, "Auth is not configured")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing bearer token")
    try:
        return verify_token(authorization[7:])
    except Exception:  # expired, forged, wrong project, cert fetch failure
        raise HTTPException(401, "Invalid token") from None


_hits: dict[str, deque] = defaultdict(deque)
_lock = threading.Lock()


def check_rate_limit(uid: str) -> None:
    """Allow RATE_LIMIT_PER_DAY calls per rolling 24 h per user (single instance, in memory)."""
    now = time.monotonic()
    with _lock:
        hits = _hits[uid]
        while hits and now - hits[0] > 86400:
            hits.popleft()
        if len(hits) >= config.RATE_LIMIT_PER_DAY:
            retry = int(86400 - (now - hits[0])) + 1
            raise HTTPException(429, "Daily limit reached", headers={"Retry-After": str(retry)})
        hits.append(now)
