"""
LingoFlow — Spaced Repetition System (SM-2 Algorithm)

SuperMemo 2 (SM-2) algorithm implementation for vocabulary review scheduling.

The SM-2 algorithm determines when a word should next be reviewed based on
how well the user recalled it (quality rating 0-5):

Quality ratings:
  5 — Perfect recall, immediate
  4 — Correct with slight hesitation
  3 — Correct with serious difficulty
  2 — Incorrect, but on seeing answer it seemed easy
  1 — Incorrect, but on seeing answer it seemed familiar
  0 — Complete blackout

Reference: https://www.supermemo.com/en/blog/application-of-a-computer-to-improve-the-results-obtained-in-working-with-the-supermemo-method
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


@dataclass(frozen=True)
class SM2Result:
    """Result of one SM-2 review calculation."""
    next_review_at: datetime
    interval_days: int
    ease_factor: float
    repetitions: int
    should_reset: bool     # True if quality < 3 (failed recall)


class SM2Algorithm:
    """
    Pure implementation of the SuperMemo 2 algorithm.
    
    This class has no dependencies — it is a pure calculation function.
    It can be tested with no external services.
    """

    MIN_EASE_FACTOR: float = 1.3
    DEFAULT_EASE_FACTOR: float = 2.5
    MAX_EASE_FACTOR: float = 3.5

    def calculate_next_review(
        self,
        quality: int,
        repetitions: int,
        ease_factor: float,
        interval_days: int,
        reviewed_at: datetime | None = None,
    ) -> SM2Result:
        """
        Calculate the next review parameters based on SM-2.
        
        Args:
            quality: 0-5 recall quality rating
            repetitions: Number of successful reviews so far
            ease_factor: Current ease factor (starts at 2.5)
            interval_days: Current review interval in days
            reviewed_at: When the review happened (defaults to now)
        
        Returns:
            SM2Result with next review date and updated parameters
        """
        if not 0 <= quality <= 5:
            raise ValueError(f"Quality must be 0-5, got {quality}")

        now = reviewed_at or datetime.now(UTC)

        # Failed recall — reset to beginning
        if quality < 3:
            new_repetitions = 0
            new_interval = 1
            # Ease factor decreases on failure, but not below minimum
            new_ease = max(
                self.MIN_EASE_FACTOR,
                ease_factor - 0.20,
            )
            return SM2Result(
                next_review_at=now + timedelta(days=new_interval),
                interval_days=new_interval,
                ease_factor=new_ease,
                repetitions=new_repetitions,
                should_reset=True,
            )

        # Successful recall — calculate next interval
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = round(interval_days * ease_factor)

        # Ease factor adjustment based on quality
        # Higher quality → easier factor (longer intervals)
        # Lower quality → harder factor (shorter intervals)
        new_ease = ease_factor + (
            0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)
        )
        new_ease = max(self.MIN_EASE_FACTOR, min(self.MAX_EASE_FACTOR, new_ease))
        new_repetitions = repetitions + 1

        return SM2Result(
            next_review_at=now + timedelta(days=new_interval),
            interval_days=new_interval,
            ease_factor=round(new_ease, 4),
            repetitions=new_repetitions,
            should_reset=False,
        )

    def get_initial_schedule(self) -> SM2Result:
        """Return the initial schedule for a brand new word."""
        now = datetime.now(UTC)
        return SM2Result(
            next_review_at=now + timedelta(days=1),
            interval_days=1,
            ease_factor=self.DEFAULT_EASE_FACTOR,
            repetitions=0,
            should_reset=False,
        )
