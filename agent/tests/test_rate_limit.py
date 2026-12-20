from app.rate_limit import RateLimiter


class FakeClock:
    def __init__(self, seconds: float) -> None:
        self.seconds = seconds

    def __call__(self) -> float:
        return self.seconds


def test_a_visitor_over_the_limit_is_refused_until_the_next_minute() -> None:
    clock = FakeClock(120.0)  # 00:02:00
    limiter = RateLimiter(clock)
    assert [limiter.allow("agent:1.2.3.4", 2) for _ in range(3)] == [True, True, False]

    clock.seconds = 179.9  # still the same minute
    assert limiter.allow("agent:1.2.3.4", 2) is False

    clock.seconds = 180.0  # next minute: the counter starts again
    assert limiter.allow("agent:1.2.3.4", 2) is True


def test_each_visitor_has_their_own_counter() -> None:
    limiter = RateLimiter(FakeClock(0.0))
    assert limiter.allow("agent:1.1.1.1", 1) is True
    assert limiter.allow("agent:2.2.2.2", 1) is True
    assert limiter.allow("agent:1.1.1.1", 1) is False


def test_old_minutes_are_forgotten() -> None:
    # Memory never holds more than the current minute's visitors.
    clock = FakeClock(0.0)
    limiter = RateLimiter(clock)
    for visitor in range(100):
        limiter.allow(f"agent:{visitor}", 5)
    clock.seconds = 60.0
    limiter.allow("agent:new", 5)
    assert limiter.counts == {"agent:new": 1}
