from app.backoff import Backoff
from app.cooldown import Cooldown


def test_backoff_doubles_up_to_the_maximum_and_resets() -> None:
    backoff = Backoff(1, 30)

    assert [backoff.next() for _ in range(8)] == [1, 2, 4, 8, 16, 30, 30, 30]
    backoff.reset()
    assert backoff.next() == 1


def test_cooldown_lets_one_through_per_period() -> None:
    cooldown = Cooldown(30)

    assert cooldown.allow(100.0)
    assert not cooldown.allow(101.0)
    assert not cooldown.allow(129.9)
    assert cooldown.allow(130.0)
    assert not cooldown.allow(140.0)


def test_a_blocked_attempt_does_not_extend_the_pause() -> None:
    cooldown = Cooldown(10)

    assert cooldown.allow(0.0)
    assert not cooldown.allow(9.0)
    assert cooldown.allow(10.0)


def test_zero_seconds_turns_the_pause_off() -> None:
    cooldown = Cooldown(0)

    assert cooldown.allow(5.0)
    assert cooldown.allow(5.0)
