from pathlib import Path
from typing import Any

import pytest
import yaml

from app.content import COURSE_LESSONS, COURSES, DEFAULT_COURSE, load_labs


def _load(tmp_path: Path, theory: bool = False, **fields: Any) -> tuple[Any, list[str]]:
    data: dict[str, Any] = {
        "id": "x",
        "title": {"en": "T", "he": "ת"},
        "description": {"en": "D", "he": "ד"},
        "image": "term",
        "status": "published",
        "module": 1,
        "lesson": 1,
        "tasks": [
            {
                "id": "q",
                "kind": "quiz",
                "question": {"en": "?", "he": "?"},
                "options": [{"en": "a", "he": "א"}, {"en": "b", "he": "ב"}],
                "correct": 0,
            }
        ],
    }
    data.update(fields)
    data = {k: v for k, v in data.items() if v is not None}
    lab_dir = tmp_path / "c" / "x"
    lab_dir.mkdir(parents=True)
    (lab_dir / "lab.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    for lang in (("en", "he") if theory else ()):
        (lab_dir / f"theory.{lang}.md").write_text("t", encoding="utf-8")
    result = load_labs(tmp_path)
    return result.labs.get("c/x") or result.labs.get("x"), next(iter(result.errors.values()), [])


def test_constants() -> None:
    assert COURSES == ("multi-engineering", "java")
    assert DEFAULT_COURSE == "multi-engineering"
    assert COURSE_LESSONS["multi-engineering"][1] == (5, 14)
    assert COURSE_LESSONS["java"][7] == (15, 16)


def test_missing_course_means_multi_engineering(tmp_path: Path) -> None:
    lab, errs = _load(tmp_path, module=1, lesson=5)
    assert errs == [] and lab.course == "multi-engineering"


def test_java_lab_loads(tmp_path: Path) -> None:
    lab, errs = _load(tmp_path, theory=True, course="java", module=2, lesson=5)
    assert errs == [] and lab.course == "java"


def test_java_lesson_out_of_range(tmp_path: Path) -> None:
    lab, errs = _load(tmp_path, course="java", module=1, lesson=4)
    assert lab is None
    assert "lesson: 4 is outside module 1 range 1-3" in errs


def test_multi_engineering_range_is_its_own(tmp_path: Path) -> None:
    _, errs = _load(tmp_path, module=1, lesson=4)
    assert "lesson: 4 is outside module 1 range 5-14" in errs


def test_module_the_course_lacks(tmp_path: Path) -> None:
    lab, errs = _load(tmp_path, course="java", module=0, lesson=1)
    assert lab is None and any(e.startswith("module:") for e in errs)


@pytest.mark.parametrize("bad", ["python", "Java", "JAVA", "", 5, ["java"], "multi_engineering"])
def test_unknown_course_rejected(tmp_path: Path, bad: Any) -> None:
    lab, errs = _load(tmp_path, course=bad)
    assert lab is None
    course_errs = [e for e in errs if e.startswith("course:")]
    assert course_errs and "multi-engineering" in course_errs[0] and "java" in course_errs[0]
