class Cooldown:
    """Lets one thing through per `seconds`. Time is passed in, so tests do not have to wait."""

    def __init__(self, seconds: float) -> None:
        self._seconds = seconds
        self._last: float | None = None

    def allow(self, now: float) -> bool:
        if self._last is not None and now - self._last < self._seconds:
            return False
        self._last = now
        return True
