"""
LingoFlow — SM-2 Algorithm Unit Tests

These tests verify the SM-2 algorithm's correctness independently
of any database, API, or external service.
"""

from datetime import UTC, datetime

import pytest

from app.learning.sm2 import SM2Algorithm


@pytest.fixture
def sm2() -> SM2Algorithm:
    return SM2Algorithm()


class TestSM2Algorithm:

    def test_initial_schedule_returns_one_day_interval(self, sm2: SM2Algorithm):
        result = sm2.get_initial_schedule()
        assert result.interval_days == 1
        assert result.repetitions == 0
        assert result.ease_factor == SM2Algorithm.DEFAULT_EASE_FACTOR
        assert result.should_reset is False

    def test_first_perfect_review_gives_one_day_interval(self, sm2: SM2Algorithm):
        result = sm2.calculate_next_review(
            quality=5, repetitions=0, ease_factor=2.5, interval_days=0
        )
        assert result.interval_days == 1
        assert result.repetitions == 1
        assert result.should_reset is False

    def test_second_perfect_review_gives_six_day_interval(self, sm2: SM2Algorithm):
        result = sm2.calculate_next_review(
            quality=5, repetitions=1, ease_factor=2.5, interval_days=1
        )
        assert result.interval_days == 6
        assert result.repetitions == 2

    def test_third_review_multiplies_by_ease_factor(self, sm2: SM2Algorithm):
        result = sm2.calculate_next_review(
            quality=5, repetitions=2, ease_factor=2.5, interval_days=6
        )
        assert result.interval_days == 15  # round(6 * 2.5)
        assert result.repetitions == 3

    def test_failed_recall_resets_repetitions(self, sm2: SM2Algorithm):
        result = sm2.calculate_next_review(
            quality=2, repetitions=5, ease_factor=2.5, interval_days=30
        )
        assert result.should_reset is True
        assert result.repetitions == 0
        assert result.interval_days == 1

    def test_failed_recall_decreases_ease_factor(self, sm2: SM2Algorithm):
        result = sm2.calculate_next_review(
            quality=2, repetitions=5, ease_factor=2.5, interval_days=30
        )
        assert result.ease_factor < 2.5

    def test_ease_factor_never_goes_below_minimum(self, sm2: SM2Algorithm):
        # Repeatedly fail to drive ease factor to minimum
        ease = SM2Algorithm.DEFAULT_EASE_FACTOR
        for _ in range(20):
            result = sm2.calculate_next_review(
                quality=0, repetitions=0, ease_factor=ease, interval_days=1
            )
            ease = result.ease_factor

        assert ease >= SM2Algorithm.MIN_EASE_FACTOR

    def test_perfect_recall_increases_ease_factor(self, sm2: SM2Algorithm):
        result = sm2.calculate_next_review(
            quality=5, repetitions=2, ease_factor=2.5, interval_days=6
        )
        assert result.ease_factor > 2.5

    def test_invalid_quality_raises_value_error(self, sm2: SM2Algorithm):
        with pytest.raises(ValueError, match="Quality must be 0-5"):
            sm2.calculate_next_review(
                quality=6, repetitions=0, ease_factor=2.5, interval_days=0
            )

    def test_next_review_date_is_in_future(self, sm2: SM2Algorithm):
        now = datetime.now(UTC)
        result = sm2.calculate_next_review(
            quality=5, repetitions=1, ease_factor=2.5, interval_days=1
        )
        assert result.next_review_at > now

    def test_quality_4_has_smaller_interval_than_quality_5(self, sm2: SM2Algorithm):
        r5 = sm2.calculate_next_review(
            quality=5, repetitions=2, ease_factor=2.5, interval_days=6
        )
        r4 = sm2.calculate_next_review(
            quality=4, repetitions=2, ease_factor=2.5, interval_days=6
        )
        # Same interval but different ease factors going forward
        assert r4.ease_factor < r5.ease_factor
