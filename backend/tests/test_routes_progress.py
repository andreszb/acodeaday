"""Tests for progress routes."""

import uuid
from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import Difficulty, Problem, UserProgress


@pytest.mark.asyncio
async def test_get_today_backlogged_gives_new_slot_to_review(
    client: AsyncClient, auth_headers: dict, test_db: AsyncSession, test_user_id: str
):
    """With more than 2 overdue reviews, the third slot is a review; new problem stays opt-in."""
    for seq in range(1, 6):
        problem = Problem(
            id=uuid.uuid4(),
            title=f"Problem {seq}",
            slug=f"problem-{seq}",
            description="Test problem",
            difficulty=Difficulty.EASY,
            pattern=["array"],
            sequence_number=seq,
            constraints=[],
            examples={"examples": []},
        )
        test_db.add(problem)
        await test_db.flush()
        if seq <= 4:  # 4 overdue reviews, oldest first by seq
            test_db.add(
                UserProgress(
                    user_id=test_user_id,
                    problem_id=problem.id,
                    times_solved=1,
                    interval_days=3,
                    next_review_date=date.today() - timedelta(days=10 - seq),
                )
            )
    await test_db.commit()

    response = await client.get("/api/today", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()

    assert data["backlogged"] is True
    assert [p["slug"] for p in data["review_problems"]] == ["problem-1", "problem-2", "problem-3"]
    assert data["new_problem"]["slug"] == "problem-5"


@pytest.mark.asyncio
async def test_mastered_endpoints_removed(client: AsyncClient, auth_headers: dict):
    """Mastered problems no longer leave rotation, so the list and show-again are gone."""
    assert (await client.get("/api/mastered", headers=auth_headers)).status_code == 404
    response = await client.post(
        f"/api/mastered/{uuid.uuid4()}/show-again", headers=auth_headers
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_today_empty(client: AsyncClient, auth_headers: dict):
    """Test getting today's session when no problems exist."""
    response = await client.get("/api/today", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()
    assert data["review_problems"] == []
    assert data["new_problem"] is None
    assert data["total_mastered"] == 0
    assert data["total_solved"] == 0


@pytest.mark.asyncio
async def test_get_today_with_progress(
    client: AsyncClient, auth_headers: dict, problems_with_progress: list[Problem]
):
    """Test getting today's session with progress."""
    response = await client.get("/api/today", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()

    # Should have 1 review problem (overdue)
    assert len(data["review_problems"]) == 1
    assert data["review_problems"][0]["slug"] == "problem-1"

    # Should have 1 new problem (problem-3)
    assert data["new_problem"] is not None
    assert data["new_problem"]["slug"] == "problem-3"
    assert data["backlogged"] is False

    # Stats
    assert data["total_mastered"] == 1
    assert data["total_solved"] == 2


@pytest.mark.asyncio
async def test_get_progress(
    client: AsyncClient, auth_headers: dict, problems_with_progress: list[Problem]
):
    """Test getting overall progress."""
    response = await client.get("/api/progress", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()
    assert data["total_problems"] == 3
    assert data["completed_problems"] == 2
    assert data["mastered_problems"] == 1

    by_slug = {p["problem"]["slug"]: p["user_progress"] for p in data["problems"]}
    assert by_slug["problem-1"]["is_mastered"] is False
    assert by_slug["problem-2"]["is_mastered"] is True
    assert "show_again" not in by_slug["problem-2"]
    assert by_slug["problem-3"] is None


@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient):
    """Test accessing protected endpoints without auth."""
    response = await client.get("/api/today")
    assert response.status_code == 401
