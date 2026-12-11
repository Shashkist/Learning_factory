"""Course gate (#859): the CHECK list matches the code, and a missing course is the default."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app import sessions
from app.content import COURSES, DEFAULT_COURSE, course_of

MIGRATION = Path(__file__).resolve().parents[2] / "migrations" / "010_course.sql"


def check_list() -> list[str]:
    sql = MIGRATION.read_text(encoding="utf-8")
    m = re.search(r"check\s*\(\s*course\s+in\s*\(([^)]*)\)\s*\)", sql, re.IGNORECASE)
    assert m, "010_course.sql has no check (course in (...))"
    return re.findall(r"'([^']*)'", m.group(1))


def test_check_list_equals_courses():
    listed = check_list()
    assert len(listed) == len(set(listed))
    assert sorted(listed) == sorted(COURSES)


def test_column_default_is_the_default_course():
    assert f"default '{DEFAULT_COURSE}'" in MIGRATION.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "item",
    [
        {},
        {"id": "x"},
        SimpleNamespace(id="x"),
        {"course": ""},
        {"course": None},
        SimpleNamespace(course=""),
        SimpleNamespace(course=None),
        None,
    ],
)
def test_course_of_without_a_course_is_default(item: Any):
    assert course_of(item) == DEFAULT_COURSE


@pytest.mark.parametrize("course", COURSES)
def test_course_of_keeps_a_set_course(course: str):
    assert course_of({"course": course}) == course
    assert course_of(SimpleNamespace(course=course)) == course


class FakePool:
    def __init__(self, value: Any) -> None:
        self.value = value
        self.args: tuple[Any, ...] = ()

    async def fetchval(self, *args: Any) -> Any:
        self.args = args
        return self.value


def student_course(value: Any) -> str:
    return asyncio.run(sessions.student_course(FakePool(value), "hash"))


@pytest.mark.parametrize("value", [None, "", "cobol", "Java", 1])
def test_student_course_unknown_or_empty_is_default(value: Any):
    assert student_course(value) == DEFAULT_COURSE


@pytest.mark.parametrize("course", COURSES)
def test_student_course_keeps_a_known_course(course: str):
    assert student_course(course) == course


def test_student_course_asks_by_the_student_hash():
    pool = FakePool("java")
    asyncio.run(sessions.student_course(pool, "h1"))
    assert pool.args[1:] == ("h1",)
