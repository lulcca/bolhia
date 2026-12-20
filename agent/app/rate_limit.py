import time
from collections.abc import Callable


class RateLimiter:
    """Counts each visitor's messages per minute, in this process's memory ("fixed window").

    One dict holds the current minute's counters; when the minute changes, it starts empty, so it
    never grows past one minute of visitors. Trade-offs, accepted to run without Redis:
    - the counters reset on the minute, so a visitor could send `limit` messages at 12:00:59 and
      `limit` more at 12:01:00;
    - they also reset when the service restarts or sleeps;
    - with several copies of the service, each one counts on its own (we run one).

    There's no lock: allow() is plain synchronous code, and asyncio only switches between requests
    at an await, so two messages can't read the same count.
    """

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock = clock  # tests pass a fake clock to move between minutes
        self.minute = -1
        self.counts: dict[str, int] = {}

    def allow(self, key: str, limit: int) -> bool:
        minute = int(self.clock() // 60)
        if minute != self.minute:
            self.minute, self.counts = minute, {}
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key] <= limit
