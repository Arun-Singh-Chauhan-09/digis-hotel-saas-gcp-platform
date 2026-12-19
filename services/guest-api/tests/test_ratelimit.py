from app.ratelimit import TokenBucketLimiter


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_burst_then_throttle():
    clock = FakeClock()
    rl = TokenBucketLimiter(rate=1, burst=3, clock=clock)
    assert [rl.allow("h1") for _ in range(4)] == [True, True, True, False]
    clock.t = 1.0
    assert rl.allow("h1") is True


def test_noisy_hotel_does_not_starve_others():
    """Drill 02 in miniature: one hotel floods, a quiet hotel is unaffected."""
    clock = FakeClock()
    rl = TokenBucketLimiter(rate=5, burst=10, clock=clock)
    noisy = [rl.allow("noisy-hotel") for _ in range(1000)]
    assert sum(noisy) == 10
    assert all(rl.allow("quiet-hotel") for _ in range(10))
