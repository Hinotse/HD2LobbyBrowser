"""Lifetime of one Orbit session started by Steam."""

from dataclasses import dataclass


@dataclass
class GameSession:
    # The protected launcher can disappear before the actual game is visible.
    started: float
    seen: bool = False
    missing_since: float | None = None

    def finished(self, running: bool, now: float) -> bool:
        if running:
            self.seen = True
            self.missing_since = None
            return False
        if not self.seen:
            return now - self.started >= 180
        if self.missing_since is None:
            self.missing_since = now
        return now - self.missing_since >= 3
