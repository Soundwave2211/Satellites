from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


_REQUESTS: dict[str, deque[float]] = defaultdict(deque)


async def rate_limit_middleware(request: Request, call_next):
    key = request.client.host if request.client else "unknown"
    now = time.time()
    window = 60.0
    limit = 240
    bucket = _REQUESTS[key]
    while bucket and now - bucket[0] > window:
        bucket.popleft()
    if len(bucket) >= limit:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please retry shortly.")
    bucket.append(now)
    return await call_next(request)
