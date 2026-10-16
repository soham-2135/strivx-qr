import math
import threading
import time

from fastapi import HTTPException


class Limiter:
    """One process/worker only; bounded fixed windows reset on restart."""

    def __init__(self) -> None:
        self.buckets: dict[str, tuple[int, float]] = {}
        self.lock = threading.Lock()

    def check(self, key: str, limit: int, window: int) -> None:
        with self.lock:
            at = time.monotonic()
            if len(self.buckets) >= 10000:
                self.buckets = {
                    item: value for item, value in self.buckets.items() if value[1] > at
                }
                if len(self.buckets) >= 10000:
                    raise HTTPException(429, "rate_limited", headers={"Retry-After": str(window)})
            count, expiry = self.buckets.get(key, (0, at + window))
            if expiry <= at:
                count, expiry = 0, at + window
            if count >= limit:
                raise HTTPException(
                    429,
                    "rate_limited",
                    headers={"Retry-After": str(max(1, math.ceil(expiry - at)))},
                )
            self.buckets[key] = (count + 1, expiry)


limiter = Limiter()
