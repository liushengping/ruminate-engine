"""
Ruminate-Engine FSRS (Free Spaced Repetition Scheduler)

Simplified but effective FSRS implementation based on the FSRS-5 algorithm.
Reference: https://github.com/open-spaced-repetition/fsrs4anki
"""

import math
from datetime import date, timedelta
from dataclasses import dataclass

from app.core.config import get_settings

settings = get_settings()


@dataclass
class CardScheduling:
    """Result of FSRS scheduling."""
    stability: float
    difficulty: float
    elapsed_days: int
    scheduled_days: int
    reps: int
    lapses: int
    state: int  # 0=New, 1=Learning, 2=Review, 3=Relearning
    last_review_date: date
    next_review_date: date


class FSRS:
    """
    FSRS-5 algorithm implementation.

    Rating: 1=Again, 2=Hard, 3=Good, 4=Easy
    State: 0=New, 1=Learning, 2=Review, 3=Relearning
    """

    # Default FSRS-5 parameters (trained on open datasets)
    DEFAULT_W = [
        0.4, 0.6, 2.4, 5.8, 4.93, 0.94, 0.86, 0.01,
        1.49, 0.14, 0.94, 2.18, 0.05, 0.34, 1.26, 0.29, 2.61,
        0.79, 0.04, 1.13,
    ]

    def __init__(
        self,
        w: list[float] | None = None,
        request_retention: float | None = None,
        maximum_interval: int | None = None,
    ):
        self.w = w or self.DEFAULT_W
        self.request_retention = request_retention or settings.FSRS_REQUEST_RETENTION
        self.maximum_interval = maximum_interval or settings.FSRS_MAXIMUM_INTERVAL

    def _clamp_difficulty(self, d: float) -> float:
        return max(1.0, min(10.0, d))

    def _init_difficulty(self, rating: int) -> float:
        """Initial difficulty based on first rating."""
        return self._clamp_difficulty(self.w[4] - (rating - 3) * self.w[5])

    def _init_stability(self, rating: int) -> float:
        """Initial stability based on first rating.
        Returns stability in days - lower values mean shorter initial intervals.
        """
        # Use a simpler, more conservative initial stability
        # Rating 1(Again)=0.4d, 2(Hard)=0.6d, 3(Good)=2.4d, 4(Easy)=5.8d
        base = [0, self.w[0], self.w[1], self.w[2], self.w[3]]
        return max(0.01, base[rating])

    def _next_difficulty(self, d: float, rating: int) -> float:
        """Update difficulty after review."""
        delta = self.w[9] * (4 - rating)
        new_d = d - delta
        return self._clamp_difficulty(self.w[10] * new_d + (1 - self.w[10]) * d)

    def _next_interval(self, s: float) -> int:
        """Calculate next review interval from stability."""
        interval = s * (1 / self.request_retention - 1)
        return min(max(1, round(interval)), self.maximum_interval)

    def review(
        self,
        rating: int,
        stability: float | None = None,
        difficulty: float | None = None,
        elapsed_days: int = 0,
        reps: int = 0,
        lapses: int = 0,
        state: int = 0,
        last_review_date: date | None = None,
    ) -> CardScheduling:
        """
        Process a review and return updated scheduling.

        Args:
            rating: 1=Again, 2=Hard, 3=Good, 4=Easy
            stability: Current memory stability
            difficulty: Current difficulty (1-10)
            elapsed_days: Days since last review
            reps: Total review count
            lapses: Total lapse count
            state: 0=New, 1=Learning, 2=Review, 3=Relearning
            last_review_date: Date of last review

        Returns:
            CardScheduling with all updated fields
        """
        today = date.today()

        # --- First review (new card) ---
        if stability is None or difficulty is None:
            d = self._init_difficulty(rating)
            s = self._init_stability(rating)
            new_state = 1 if rating == 1 else 2  # Learning or Review
            interval = 1 if rating >= 2 else 0
            return CardScheduling(
                stability=s,
                difficulty=d,
                elapsed_days=0,
                scheduled_days=interval,
                reps=1,
                lapses=1 if rating == 1 else 0,
                state=new_state,
                last_review_date=today,
                next_review_date=today + timedelta(days=interval),
            )

        # --- Subsequent reviews ---
        if rating == 1:  # Again
            # Forget: stability decreases
            new_s = self.w[11] * (difficulty ** (-self.w[12])) * (
                (elapsed_days + 1) ** (-self.w[13]) * (stability + 1) ** self.w[14] - 1
            )
            new_s = max(self.w[7], min(new_s, stability))
            new_d = self._next_difficulty(difficulty, rating)
            new_lapses = lapses + 1
            new_state = 3  # Relearning
            interval = 0
        else:
            # Recall: stability increases
            retrievability = (1 + elapsed_days / (9 * stability)) ** (-1)
            new_s = stability * (
                1
                + math.exp(self.w[15])
                * (11 - difficulty)
                * stability ** (-self.w[16])
                * (math.exp(self.w[17] * (1 - retrievability)) - 1)
                * self.request_retention ** (-self.w[18])
            )
            new_d = self._next_difficulty(difficulty, rating)
            new_lapses = lapses
            new_state = 2  # Review
            interval = self._next_interval(new_s)

        return CardScheduling(
            stability=new_s,
            difficulty=new_d,
            elapsed_days=elapsed_days,
            scheduled_days=interval,
            reps=reps + 1,
            lapses=new_lapses,
            state=new_state,
            last_review_date=today,
            next_review_date=today + timedelta(days=interval),
        )


# Convenience singleton
fsrs = FSRS()
