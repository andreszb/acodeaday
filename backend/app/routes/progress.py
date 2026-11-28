"""API routes for user progress and spaced repetition."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.connection import get_db
from app.middleware.auth import get_current_user
from app.schemas.progress import (
    PatternGroupSchema,
    PatternsResponse,
    ProblemBasicSchema,
    ProblemProgressSchema,
    ProblemWithProgressSchema,
    ProgressResponse,
    TodaySessionResponse,
    UserProgressBasicSchema,
)
from app.services.progress import (
    get_all_problems_with_progress,
    get_problems_by_pattern,
    get_todays_problems,
    get_user_progress_stats,
)

router = APIRouter(prefix="/api", tags=["progress"])


@router.get("/today", response_model=TodaySessionResponse)
async def get_today(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get today's session: 2 reviews + 1 new problem, or 3 reviews when behind.

    When backlogged, new_problem is still returned so the UI can offer it as opt-in.
    """
    user_id = user["id"]

    review_problems, review_progress, new_problem, backlogged = await get_todays_problems(
        db, user_id
    )

    # Get total mastered and solved counts
    stats = await get_user_progress_stats(db, user_id)

    # Build response with review problems
    review_list = []
    for problem, progress in zip(review_problems, review_progress):
        review_list.append(
            ProblemProgressSchema(
                id=problem.id,
                title=problem.title,
                slug=problem.slug,
                difficulty=problem.difficulty,
                pattern=problem.pattern,
                sequence_number=problem.sequence_number,
                times_solved=progress.times_solved,
                last_solved_at=progress.last_solved_at,
                next_review_date=progress.next_review_date,
                is_mastered=progress.is_mastered,
            )
        )

    # Build new problem response
    new_problem_schema = None
    if new_problem:
        new_problem_schema = ProblemProgressSchema(
            id=new_problem.id,
            title=new_problem.title,
            slug=new_problem.slug,
            difficulty=new_problem.difficulty,
            pattern=new_problem.pattern,
            sequence_number=new_problem.sequence_number,
            times_solved=0,
            last_solved_at=None,
            next_review_date=None,
            is_mastered=False,
        )

    return TodaySessionResponse(
        review_problems=review_list,
        new_problem=new_problem_schema,
        backlogged=backlogged,
        total_mastered=stats["mastered_count"],
        total_solved=stats["solved_count"],
    )


@router.get("/progress", response_model=ProgressResponse)
async def get_progress(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get user's overall progress across all problems.

    Returns all problems with user progress, plus summary counts.
    """
    user_id = user["id"]

    # Get all problems with progress
    problems_with_progress = await get_all_problems_with_progress(db, user_id)

    # Build problem list with nested structure
    problems_list = []
    completed_count = 0
    mastered_count = 0

    for problem, progress in problems_with_progress:
        problem_schema = ProblemBasicSchema(
            id=problem.id,
            title=problem.title,
            slug=problem.slug,
            difficulty=problem.difficulty,
            pattern=problem.pattern,
            sequence_number=problem.sequence_number,
        )

        progress_schema = None
        if progress:
            progress_schema = UserProgressBasicSchema(
                times_solved=progress.times_solved,
                last_solved_at=progress.last_solved_at,
                next_review_date=progress.next_review_date,
                is_mastered=progress.is_mastered,
            )
            if progress.times_solved > 0:
                completed_count += 1
            if progress.is_mastered:
                mastered_count += 1

        problems_list.append(
            ProblemWithProgressSchema(
                problem=problem_schema,
                user_progress=progress_schema,
            )
        )

    return ProgressResponse(
        problems=problems_list,
        total_problems=len(problems_with_progress),
        completed_problems=completed_count,
        mastered_problems=mastered_count,
    )


@router.get("/patterns", response_model=PatternsResponse)
async def get_patterns(
    user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all problems grouped by their primary pattern.

    Returns problems organized by pattern with user progress,
    allowing users to focus on specific concepts.
    """
    user_id = user["id"]

    # Get problems grouped by pattern
    pattern_groups = await get_problems_by_pattern(db, user_id)

    # Build response
    patterns_list = []
    for pattern_name, problems_with_progress in pattern_groups.items():
        problems_list = []
        solved_count = 0
        mastered_count = 0

        for problem, progress in problems_with_progress:
            problem_schema = ProblemBasicSchema(
                id=problem.id,
                title=problem.title,
                slug=problem.slug,
                difficulty=problem.difficulty,
                pattern=problem.pattern,
                sequence_number=problem.sequence_number,
            )

            progress_schema = None
            if progress:
                progress_schema = UserProgressBasicSchema(
                    times_solved=progress.times_solved,
                    last_solved_at=progress.last_solved_at,
                    next_review_date=progress.next_review_date,
                    is_mastered=progress.is_mastered,
                )
                if progress.times_solved > 0:
                    solved_count += 1
                if progress.is_mastered:
                    mastered_count += 1

            problems_list.append(
                ProblemWithProgressSchema(
                    problem=problem_schema,
                    user_progress=progress_schema,
                )
            )

        patterns_list.append(
            PatternGroupSchema(
                pattern=pattern_name,
                problems=problems_list,
                total_count=len(problems_list),
                solved_count=solved_count,
                mastered_count=mastered_count,
            )
        )

    # Sort patterns alphabetically
    patterns_list.sort(key=lambda p: p.pattern)

    return PatternsResponse(
        patterns=patterns_list,
        total_patterns=len(patterns_list),
    )
