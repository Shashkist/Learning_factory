"""Course gate (#859): the CHECK list never outgrows the code; a missing course is the default."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app import sessions
from app.content import COURSES, DEFAULT_COURSE, course_of

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"
MIGRATION = MIGRATIONS / "010_course.sql"
CHECK = re.compile(r"check\s*\(\s*course\s+in\s*\(([^)]*)\)\s*\)", re.IGNORECASE)


def check_list(folder: Path = MIGRATIONS) -> list[str]:
    """The course CHECK list of the newest migration that defines one (D256)."""
    newest: list[str] | None = None
    for path in sorted(folder.glob("*.sql"), key=lambda p: p.name):
        for m in CHECK.finditer(path.read_text(encoding="utf-8")):
            newest = re.findall(r"'([^']*)'", m.group(1))
    assert newest is not None, "no migration has check (course in (...))"
    return newest


def guard(listed: list[str], courses: tuple[str, ...] = COURSES) -> None:
    """The database never allows a course the code does not know (D255, D256)."""
    assert len(listed) == len(set(listed))
    assert set(listed) <= set(courses)
    assert DEFAULT_COURSE in listed


def test_check_list_is_never_wider_than_courses():
    guard(check_list())


def test_a_later_widening_migration_is_refused(tmp_path: Path):
    sql = MIGRATION.read_text(encoding="utf-8")
    (tmp_path / "010_course.sql").write_text(sql, encoding="utf-8")
    listed = ", ".join(f"'{c}'" for c in (*COURSES, "python"))
    (tmp_path / "013_course_python.sql").write_text(
        f"alter table students add constraint c check (course in ({listed}));\n", encoding="utf-8"
    )
    with pytest.raises(AssertionError):
        guard(check_list(tmp_path))


def test_code_ahead_of_the_migration_is_accepted():
    guard(check_list(), (*COURSES, "python"))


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
