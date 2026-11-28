"""Pydantic schemas for user progress and spaced repetition."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.db.tables import Difficulty


class UserProgressSchema(BaseModel):
    """User's progress on a specific problem."""

    problem_id: UUID
    times_solved: int
    last_solved_at: datetime | None
    next_review_date: date | None
    is_mastered: bool

    model_config = {"from_attributes": True}


class ProblemProgressSchema(BaseModel):
    """Problem with user's progress info."""

    # Problem info
    id: UUID
    title: str
    slug: str
    difficulty: Difficulty
    pattern: list[str]
    sequence_number: int
    leetcode_no: int | None = None

    # User progress
    times_solved: int = 0
    last_solved_at: datetime | None = None
    next_review_date: date | None = None
    is_mastered: bool = False


class TodaySessionResponse(BaseModel):
    """
    Daily session response with up to 3 problems.

    Normally 2 reviews + 1 new problem; 3 reviews when backlogged.
    """

    review_problems: list[ProblemProgressSchema] = Field(
        ..., description="Problems due for review, oldest first (max 3 when backlogged)"
    )
    new_problem: ProblemProgressSchema | None = Field(
        None, description="Next unsolved problem"
    )
    backlogged: bool = Field(
        False,
        description="More reviews are overdue than the daily cap; the new-problem slot went to a review",
    )
    total_mastered: int = Field(..., description="Problems with a review interval of 30+ days")
    total_solved: int = Field(..., description="Total problems solved at least once")


# --- Schemas for /api/progress endpoint ---


class ProblemBasicSchema(BaseModel):
    """Basic problem info for progress list."""

    id: UUID
    title: str
    slug: str
    difficulty: Difficulty
    pattern: list[str]
    sequence_number: int
    leetcode_no: int | None = None

    model_config = {"from_attributes": True}


class UserProgressBasicSchema(BaseModel):
    """User progress info for progress list."""

    times_solved: int
    last_solved_at: datetime | None
    next_review_date: date | None
    is_mastered: bool

    model_config = {"from_attributes": True}


class ProblemWithProgressSchema(BaseModel):
    """Problem with its user progress (nested structure for frontend)."""

    problem: ProblemBasicSchema
    user_progress: UserProgressBasicSchema | None


class ProgressResponse(BaseModel):
    """Overview of user's progress across all problems."""

    problems: list[ProblemWithProgressSchema] = Field(
        ..., description="All problems with user progress"
    )
    total_problems: int = Field(..., description="Total problems in dataset")
    completed_problems: int = Field(..., description="Problems solved at least once")
    mastered_problems: int = Field(..., description="Problems with a review interval of 30+ days")



class SubmissionSchema(BaseModel):
    """Schema for submission history."""

    id: UUID
    problem_id: UUID
    problem_title: str
    code: str
    language: str
    passed: bool
    runtime_ms: int | None
    memory_kb: int | None
    submitted_at: datetime

    # Test result summary
    total_test_cases: int = 0
    passed_count: int = 0

    # First failed test details (None if all passed)
    failed_test_number: int | None = None
    failed_input: dict | list | None = None
    failed_output: dict | list | int | float | str | bool | None = None
    failed_expected: dict | list | int | float | str | bool | None = None

    model_config = {"from_attributes": True}


# --- Schemas for pattern grouping ---


class PatternGroupSchema(BaseModel):
    """A group of problems sharing the same primary pattern."""

    pattern: str = Field(..., description="The pattern name (e.g., 'dynamic-programming')")
    problems: list[ProblemWithProgressSchema] = Field(
        ..., description="Problems with this primary pattern"
    )
    total_count: int = Field(..., description="Total problems in this pattern")
    solved_count: int = Field(..., description="Problems solved at least once")
    mastered_count: int = Field(..., description="Problems in this pattern with a 30+ day interval")


class PatternsResponse(BaseModel):
    """Response with all problems grouped by their primary pattern."""

    patterns: list[PatternGroupSchema] = Field(
        ..., description="Problems grouped by primary pattern, sorted by pattern name"
    )
    total_patterns: int = Field(..., description="Total unique patterns")
