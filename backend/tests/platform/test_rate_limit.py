from backend.engine.account.rate_limit import RateLimiter


def test_people_sharing_one_network_address_do_not_block_each_other():
    # a mobile network or a college Wi-Fi puts many learners behind one address
    rl = RateLimiter(per_user=5, per_address=3)
    for _ in range(5):
        assert rl.check("learner-1", "203.0.113.7", now=100.0)
    assert not rl.check("learner-1", "203.0.113.7", now=100.5)  # one learner cannot flood...
    for u in ("learner-2", "learner-3", "learner-4"):
        assert rl.check(u, "203.0.113.7", now=100.5)  # ...but the others on the same address are untouched


def test_anonymous_requests_are_limited_by_address_and_the_window_slides():
    rl = RateLimiter(per_user=5, per_address=3)
    assert all(rl.check(None, "198.51.100.2", now=10.0) for _ in range(3))
    assert not rl.check(None, "198.51.100.2", now=10.1)
    assert rl.check(None, "198.51.100.2", now=71.0)  # a minute later it is allowed again


def test_idle_learners_are_forgotten():
    rl = RateLimiter(per_user=5, per_address=3)
    for i in range(500):
        rl.check(f"u{i}", "x", now=0.0)
    assert rl.size() == 500
    rl.check("someone-new", "x", now=500.0)  # much later: the old entries are swept
    assert rl.size() <= 2
