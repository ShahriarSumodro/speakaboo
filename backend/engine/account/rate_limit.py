"""
Request rate limiting.

The limit follows the person, not the network address. In Bangladesh whole neighbourhoods share one mobile-network address
(carrier-grade NAT), and a school or college shares one Wi-Fi address: counting per address would lock a whole class out
because a few people are practising. Signed-in requests are counted per learner; only anonymous requests (login, health)
are counted per address.

In-memory sliding window. Idle keys are dropped so the table does not grow without end.
"""

import time
from collections import defaultdict
from typing import Optional

PER_USER_PER_MINUTE = 240  # a class is ~15 requests; hands-free talk and its heartbeat ~10 a minute
PER_ADDRESS_PER_MINUTE = 120  # only for requests with no signed-in learner
SWEEP_EVERY_S = 60.0


class RateLimiter:
    def __init__(self, per_user: int = PER_USER_PER_MINUTE, per_address: int = PER_ADDRESS_PER_MINUTE):
        self._per_user = per_user
        self._per_address = per_address
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._last_sweep = 0.0

    def check(self, user_id: Optional[str], address: str, now: Optional[float] = None) -> bool:
        """True if this request is allowed (and counts it)."""
        now = time.time() if now is None else now
        key, limit = (f"u:{user_id}", self._per_user) if user_id else (f"ip:{address}", self._per_address)
        recent = [t for t in self._hits[key] if t > now - 60.0]
        if len(recent) >= limit:
            self._hits[key] = recent
            return False
        recent.append(now)
        self._hits[key] = recent
        if now - self._last_sweep > SWEEP_EVERY_S:
            self._sweep(now)
        return True

    def _sweep(self, now: float) -> None:
        self._last_sweep = now
        for key in [k for k, v in self._hits.items() if not v or v[-1] < now - 60.0]:
            del self._hits[key]

    def size(self) -> int:
        return len(self._hits)
