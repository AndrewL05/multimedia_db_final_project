# Work limit for matching: a step count and an optional time deadline.
from __future__ import annotations

import time


class Budget:
    # tick() returns False once the budget is spent, and keeps returning False.

    CLOCK_EVERY = 64  # steps between clock reads

    def __init__(self, max_steps: int = 100_000, deadline: float | None = None):
        self.max_steps = max_steps
        self.deadline = deadline  # a time.perf_counter() value
        self.steps = 0
        self.exhausted = False
        self.reason: str | None = None  # "step_budget" or "time_budget"

    def tick(self) -> bool:
        if self.exhausted:
            return False
        self.steps += 1
        if self.steps > self.max_steps:
            self.exhausted, self.reason = True, "step_budget"
            return False
        if (
            self.deadline is not None
            and self.steps % self.CLOCK_EVERY == 0
            and time.perf_counter() >= self.deadline
        ):
            self.exhausted, self.reason = True, "time_budget"
            return False
        return True
