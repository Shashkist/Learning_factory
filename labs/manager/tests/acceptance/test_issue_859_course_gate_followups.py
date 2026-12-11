"""Exam for #859: course gate follow-ups (review of #832).

Criteria:
1. The newest course CHECK list across migrations/*.sql is never wider than
   app.content.COURSES and holds the default course (D256, amends D255).
2. The docs say a new course ships in code before its migration, and why
   (deploy.sh rollback never undoes a migration; sessions.student_course maps an
   unknown course to the default course).
3. classtable.published(labs, course) takes course as a required argument.
4. content.course_of (missing key, missing attribute, empty value -> default course)
   and the student_course fallback for an unknown course -> default course.

No Docker and no Postgres: student_course is driven with a fake pool.
"""

from __future__ import annotations

import asyncio
import inspect
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app import classtable, content, sessions

MANAGER = Path(__file__).resolve().parents[2]
REPO = MANAGER.parents[1]
MIGRATION = MANAGER / "migrations" / "010_course.sql"


# 1. CHECK list never wider than COURSES -------------------------------------
# D256: the newest `check (course in (...))` across the migrations (file-name order)
# is a subset of COURSES, holds the default course, and has no duplicates. A course
# may sit in COURSES before its migration (code ships first, D255).

_CHECK_RE = re.compile(r"check\s*\(\s*course\s+in\s*\(([^)]*)\)\s*\)", re.IGNORECASE)


def _newest_check_list(folder: Path) -> list[str]:
    found: list[str] = []
    for f in sorted(folder.glob("*.sql"), key=lambda p: p.name):
        for m in _CHECK_RE.finditer(f.read_text(encoding="utf-8")):
            found = re.findall(r"'([^']*)'", m.group(1))
    assert found, f"no `check (course in (...))` in any migration under {folder}"
    return found


def _assert_check_guard(folder: Path, courses: tuple[str, ...], default: str) -> None:
    listed = _newest_check_list(folder)
    assert len(listed) == len(set(listed)), "duplicate course in the CHECK list"
    extra = set(listed) - set(courses)
    assert not extra, f"the CHECK list allows courses the code does not know: {sorted(extra)}"
    assert default in listed, "the CHECK list does not contain the default course"


def _check_list() -> list[str]:
    return _newest_check_list(MANAGER / "migrations")


def test_course_check_list_is_never_wider_than_courses() -> None:
    _assert_check_guard(MANAGER / "migrations", tuple(content.COURSES), content.DEFAULT_COURSE)


def _write(folder: Path, name: str, courses: list[str]) -> None:
    items = ", ".join(f"'{c}'" for c in courses)
    (folder / name).write_text(
        f"alter table students add constraint c check (course in ({items}));\n",
        encoding="utf-8",
    )


def test_guard_with_only_010_the_real_list_passes(tmp_path: Path) -> None:
    (tmp_path / "010_course.sql").write_text(
        MIGRATION.read_text(encoding="utf-8"), encoding="utf-8"
    )
    _assert_check_guard(tmp_path, tuple(content.COURSES), content.DEFAULT_COURSE)


def test_guard_refuses_a_later_migration_widening_past_courses(tmp_path: Path) -> None:
    (tmp_path / "010_course.sql").write_text(
        MIGRATION.read_text(encoding="utf-8"), encoding="utf-8"
    )
    _write(tmp_path, "013_python.sql", [*content.COURSES, "python"])
    with pytest.raises(AssertionError):
        _assert_check_guard(tmp_path, tuple(content.COURSES), content.DEFAULT_COURSE)


def test_guard_accepts_courses_ahead_of_the_migrations(tmp_path: Path) -> None:
    (tmp_path / "010_course.sql").write_text(
        MIGRATION.read_text(encoding="utf-8"), encoding="utf-8"
    )
    _assert_check_guard(tmp_path, (*content.COURSES, "python"), content.DEFAULT_COURSE)


def test_guard_refuses_a_list_missing_the_default_course(tmp_path: Path) -> None:
    _write(tmp_path, "010_course.sql", [c for c in content.COURSES if c != content.DEFAULT_COURSE])
    with pytest.raises(AssertionError):
        _assert_check_guard(tmp_path, tuple(content.COURSES), content.DEFAULT_COURSE)


def test_guard_refuses_duplicates(tmp_path: Path) -> None:
    _write(tmp_path, "010_course.sql", [*content.COURSES, content.DEFAULT_COURSE])
    with pytest.raises(AssertionError):
        _assert_check_guard(tmp_path, tuple(content.COURSES), content.DEFAULT_COURSE)


def test_guard_newest_definition_wins_over_an_older_wide_one(tmp_path: Path) -> None:
    _write(tmp_path, "010_course.sql", [*content.COURSES, "python"])
    _write(tmp_path, "013_narrow.sql", list(content.COURSES))
    _assert_check_guard(tmp_path, tuple(content.COURSES), content.DEFAULT_COURSE)


def test_default_course_is_allowed_by_the_check_and_the_column_default() -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    assert content.DEFAULT_COURSE in _check_list()
    assert f"default '{content.DEFAULT_COURSE}'" in sql


# 2. Docs: code ships before the migration ------------------------------------


def _doc_paragraphs() -> list[str]:
    files = [REPO / "docs" / "factory" / "DECISIONS.md"]
    for root in (REPO / "docs", MANAGER, REPO / "labs" / "deploy"):
        files += [p for p in root.rglob("*.md") if ".venv" not in p.parts]
    files += [p for p in (REPO / "CONTRIBUTING.md", REPO / "README.md") if p.exists()]
    out: list[str] = []
    for f in dict.fromkeys(files):
        if f.is_file():
            out += re.split(r"\n\s*\n", f.read_text(encoding="utf-8").lower())
    return out


def test_docs_say_new_course_ships_in_code_before_its_migration_and_why() -> None:
    wanted = ("rollback", "migration", "student_course", "default")
    hits = [
        p
        for p in _doc_paragraphs()
        if all(w in p for w in wanted)
        and "course" in p
        and re.search(r"code[^.]{0,80}before[^.]{0,80}migration|before[^.]{0,60}migration", p)
        and re.search(r"never (undo|revert|roll)|not undo|does not undo|cannot undo", p)
    ]
    assert hits, (
        "no doc paragraph says: a new course ships in code before its migration; deploy.sh "
        "rollback never undoes a migration; student_course maps an unknown course to the default"
    )


# 3. published(labs, course): course is required ------------------------------


def test_published_requires_course_argument() -> None:
    param = inspect.signature(classtable.published).parameters["course"]
    assert param.default is inspect.Parameter.empty
    with pytest.raises(TypeError):
        classtable.published({})  # type: ignore[call-arg]


def test_published_filters_by_the_given_course() -> None:
    labs: dict[str, Any] = {
        "a": SimpleNamespace(id="a", status="published", module=1, lesson=1, course="java"),
        "b": SimpleNamespace(
            id="b", status="published", module=1, lesson=2, course="multi-engineering"
        ),
        "c": SimpleNamespace(id="c", status="draft", module=1, lesson=3, course="java"),
        "d": SimpleNamespace(id="d", status="published", module=1, lesson=4),
    }
    assert [x.id for x in classtable.published(labs, "java")] == ["a"]
    assert [x.id for x in classtable.published(labs, "multi-engineering")] == ["b", "d"]


# 4. course_of and the student_course fallback --------------------------------


def test_course_of_missing_key_is_default() -> None:
    assert content.course_of({"id": "x"}) == content.DEFAULT_COURSE


def test_course_of_missing_attribute_is_default() -> None:
    assert content.course_of(SimpleNamespace(id="x")) == content.DEFAULT_COURSE


@pytest.mark.parametrize("empty", ["", None])
def test_course_of_empty_value_is_default(empty: Any) -> None:
    assert content.course_of({"course": empty}) == content.DEFAULT_COURSE
    assert content.course_of(SimpleNamespace(course=empty)) == content.DEFAULT_COURSE


def test_course_of_returns_a_set_course() -> None:
    assert content.course_of({"course": "java"}) == "java"
    assert content.course_of(SimpleNamespace(course="java")) == "java"


class _Pool:
    def __init__(self, value: Any) -> None:
        self.value = value

    async def fetchval(self, *_a: Any, **_k: Any) -> Any:
        return self.value


def _student_course(value: Any) -> str:
    return asyncio.run(sessions.student_course(_Pool(value), "hash"))


def test_student_course_unknown_course_falls_back_to_default() -> None:
    assert _student_course("cobol") == content.DEFAULT_COURSE


@pytest.mark.parametrize("value", [None, ""])
def test_student_course_no_row_or_empty_is_default(value: Any) -> None:
    assert _student_course(value) == content.DEFAULT_COURSE


@pytest.mark.parametrize("course", list(content.COURSES))
def test_student_course_known_course_is_kept(course: str) -> None:
    assert _student_course(course) == course
