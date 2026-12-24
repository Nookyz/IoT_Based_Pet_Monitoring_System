class Cooldown:
    """Lets one thing through per `seconds`. Time is passed in, so tests do not have to wait."""

    def __init__(self, seconds: float) -> None:
        self._seconds = seconds
        self._last: float | None = None

    def ready(self, now: float) -> bool:
        return self._last is None or now - self._last >= self._seconds

    def start(self, now: float) -> None:
        self._last = now

    def allow(self, now: float) -> bool:
        if not self.ready(now):
            return False
        self.start(now)
        return True
