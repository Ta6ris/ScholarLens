from dataclasses import dataclass, field
from threading import Lock


@dataclass
class RunBudget:
    """Atomic quota and pause state for workers within one launch."""

    limit: int
    calls: int = 0
    blocked: bool = False
    lock: Lock = field(default_factory=Lock)

    def take(self):
        with self.lock:
            if self.blocked or self.calls >= self.limit:
                return None
            self.calls += 1
            return self.calls

    def pause(self):
        with self.lock:
            self.blocked = True
