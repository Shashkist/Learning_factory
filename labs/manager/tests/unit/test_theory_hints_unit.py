"""Theory and hints (#834): the loader rules, the stamp-once statement, the student page field."""

import asyncio
import datetime as dt
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from fastapi import HTTPException, Response

from app import tasks
from app.content import Lab, Task, load_labs
from app.student_page import assemble

QUIZ = {
    "id": "q",
    "kind": "quiz",
    "question": {"en": "?", "he": "?"},
    "options": [{"en": "a", "he": "א"}, {"en": "b", "he": "ב"}],
    "correct": 0,
}
HANDS_ON = {"id": "h", "kind": "hands-on", "checklist": [{"en": "do", "he": "עשה"}]}


def _lab(
    tmp_path: Path, course: str, theory=("en", "he"), hint=("en", "he"), task=HANDS_ON,
    lesson: int = 1,
) -> tuple[Any, list[str]]:
    d = tmp_path / "c" / "x"
    (d / "tasks" / task["id"]).mkdir(parents=True)
    data = {
        "id": "x",
        "course": course,
        "title": {"en": "T", "he": "ת"},
        "description": {"en": "D", "he": "ד"},
        "image": "term",
        "status": "published",
        "module": 1,
        "lesson": lesson,
        "tasks": [task],
    }
    (d / "lab.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    for lang in theory:
        (d / f"theory.{lang}.md").write_text("t", encoding="utf-8")
    td = d / "tasks" / task["id"]
    if task["kind"] == "hands-on":
        for name in ("task.en.md", "task.he.md", "solution.en.md", "solution.he.md"):
            (td / name).write_text("# T", encoding="utf-8")
        for name in ("setup.sh", "check.sh"):
            (td / name).write_text("true\n", encoding="utf-8")
        (td / "setup.sh").chmod(0o755)
        (td / "check.sh").chmod(0o755)
    for lang in hint:
        (td / f"hint.{lang}.md").write_text("h", encoding="utf-8")
    res = load_labs(tmp_path)
    return res.labs.get("x"), next(iter(res.errors.values()), [])


def test_java_lab_with_theory_and_hints_loads(tmp_path):
    lab, errs = _lab(tmp_path, "java")
    assert errs == [] and lab.has_theory and lab.tasks[0].has_hint


@pytest.mark.parametrize("theory", [(), ("en",), ("he",)])
def test_java_lab_needs_both_theory_files(tmp_path, theory):
    lab, errs = _lab(tmp_path, "java", theory=theory)
    assert lab is None and any("theory" in e for e in errs)


@pytest.mark.parametrize("hint", [(), ("en",), ("he",)])
def test_java_handson_needs_both_hint_files(tmp_path, hint):
    lab, errs = _lab(tmp_path, "java", hint=hint)
    assert lab is None and any("hint" in e and "h" in e for e in errs)


def test_java_quiz_needs_no_hint_and_never_has_one(tmp_path):
    lab, errs = _lab(tmp_path, "java", hint=("en", "he"), task=QUIZ)
    assert errs == [] and lab.tasks[0].has_hint is False


def test_other_course_needs_neither_and_one_language_is_not_a_hint(tmp_path):
    lab, errs = _lab(tmp_path, "multi-engineering", theory=("en",), hint=("he",), lesson=5)
    assert errs == [] and lab.has_theory is False and lab.tasks[0].has_hint is False


class _Conn:
    def __init__(self):
        self.calls: list[tuple] = []

    async def execute(self, *args):
        self.calls.append(args)

    def transaction(self):
        return self

    async def start(self):
        pass

    async def commit(self):
        pass


class _Pool:
    def __init__(self, conn):
        self.conn = conn

    async def acquire(self, timeout=None):
        return self.conn

    async def release(self, conn, timeout=None):
        pass


def _ctx(conn, tmp_path, with_hint=True):
    (tmp_path / "tasks" / "h").mkdir(parents=True)
    for lang in ("en", "he"):
        (tmp_path / "tasks" / "h" / f"hint.{lang}.md").write_text(f"hint {lang}", encoding="utf-8")
    lab = Lab(
        id="x", title={}, status="published", image="term", module=1, lesson=1, path=tmp_path,
        tasks=[Task(id="h", kind="hands-on", has_hint=with_hint)],
    )
    return SimpleNamespace(
        pool=_Pool(conn), student="s", sid="sid", lab=lab, started=time.monotonic(),
        task=lambda tid: next((t for t in lab.tasks if t.id == tid), None),
    )


def test_hint_stamps_only_the_first_view_and_touches_nothing_else(tmp_path):
    conn = _Conn()
    out = asyncio.run(tasks.hint("h", Response(), _ctx(conn, tmp_path)))
    assert out == {"hint": {"en": "hint en", "he": "hint he"}}
    sql = conn.calls[-1][0]
    assert "coalesce(task_results.hint_viewed_at, now())" in sql
    for other in ("attempts", "passed_at", "solution_viewed_at", "do update set shown_at"):
        assert other not in sql
    assert "shown_at" not in sql.replace("hint_viewed_at", "")


@pytest.mark.parametrize("tid,code", [("zzz", "unknown_task")])
def test_hint_unknown_task_is_404(tmp_path, tid, code):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(tasks.hint(tid, Response(), _ctx(_Conn(), tmp_path)))
    assert (exc.value.status_code, exc.value.detail) == (404, code)


def test_hint_without_files_is_404_and_writes_nothing(tmp_path):
    conn = _Conn()
    with pytest.raises(HTTPException) as exc:
        asyncio.run(tasks.hint("h", Response(), _ctx(conn, tmp_path, with_hint=False)))
    assert (exc.value.status_code, exc.value.detail) == (404, "no_hint")
    assert conn.calls == []


def test_student_page_reports_hint_view_as_iso_or_null():
    lab = Lab(
        id="x", title={}, status="published", image="term", module=1, lesson=1, path=Path("."),
        tasks=[Task(id="a", kind="hands-on"), Task(id="b", kind="hands-on")],
    )
    student = {
        "key": "k", "name": "n", "cohort": "c", "note": None, "disabled": False,
        "access_until": None, "cohort_until": dt.date(2027, 1, 1),
    }
    at = dt.datetime(2026, 12, 1, 10, 0, tzinfo=dt.UTC)
    body = assemble([lab], student, [], [], [], [], [], hint_views=[
        {"lab_id": "x", "task_id": "a", "at": at}
    ])
    a, b = body["labs"][0]["tasks"]
    assert a["hint_viewed_at"] == at.isoformat() and b["hint_viewed_at"] is None
