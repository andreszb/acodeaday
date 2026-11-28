"""Unit tests for the SM-2 scheduler (no database)."""

import pytest

from app.services.progress import (
    DEFAULT_EASE_FACTOR,
    MAX_INTERVAL_DAYS,
    MIN_EASE_FACTOR,
    calculate_next_review,
)


@pytest.mark.parametrize(
    ("rating", "expected"),
    [("hard", 1), ("good", 3), ("easy", 4)],
)
def test_first_rating_uses_fixed_intervals(rating: str, expected: int):
    interval, ease = calculate_next_review(0, DEFAULT_EASE_FACTOR, rating)
    assert interval == expected
    assert ease == DEFAULT_EASE_FACTOR


def test_good_keeps_growing_past_old_mastery_threshold():
    """The 30-day auto-mastery exit is gone: Good keeps scheduling reviews."""
    interval, ease = 0, DEFAULT_EASE_FACTOR
    seen = []
    for _ in range(6):
        interval, ease = calculate_next_review(interval, ease, "good")
        seen.append(interval)
    assert seen == [3, 7, 17, 42, 105, MAX_INTERVAL_DAYS]


def test_interval_capped_at_max():
    interval, _ = calculate_next_review(MAX_INTERVAL_DAYS, 3.0, "easy")
    assert interval == MAX_INTERVAL_DAYS


def test_easy_grows_faster_than_good_and_raises_ease():
    good, good_ease = calculate_next_review(10, DEFAULT_EASE_FACTOR, "good")
    easy, easy_ease = calculate_next_review(10, DEFAULT_EASE_FACTOR, "easy")
    assert (good, easy) == (25, 32)
    assert good_ease == DEFAULT_EASE_FACTOR
    assert easy_ease == pytest.approx(DEFAULT_EASE_FACTOR + 0.15)


def test_hard_grows_slowly_and_lowers_ease():
    interval, ease = calculate_next_review(10, DEFAULT_EASE_FACTOR, "hard")
    assert interval == 12
    assert ease == pytest.approx(DEFAULT_EASE_FACTOR - 0.15)


def test_again_resets_to_one_day_with_ease_floor():
    interval, ease = calculate_next_review(105, MIN_EASE_FACTOR, "again")
    assert interval == 1
    assert ease == MIN_EASE_FACTOR


def test_low_ease_still_grows_by_at_least_a_day():
    interval, _ = calculate_next_review(1, MIN_EASE_FACTOR, "good")
    assert interval == 2


def test_mastered_rating_rejected():
    with pytest.raises(ValueError):
        calculate_next_review(0, DEFAULT_EASE_FACTOR, "mastered")
