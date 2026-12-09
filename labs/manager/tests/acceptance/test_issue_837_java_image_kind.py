"""Acceptance tests for issue #837: the java image kind, its limits, its cap and the check time.

Spec docs/superpowers/specs/2026-12-07-java-course-design.md section 6 P4 and P5 (and the risk
"small memory"), plan docs/superpowers/plans/2026-12-07-java-course.md task 7. No Docker, no
database: labs go through the real loader (`app.content.load_labs`), the container spec is read
from `app.runtime.container_spec`, the cap runs through `app.admission.cap_ok` on a fake pool, and
the check budget through `app.tasks._run_check` with a fake runtime. All names are fake.

CONTRACT (the issue and the plan are silent on some details; the implementation follows this).

Loader (app.content)
  IMAGES == ("term", "code", "java"). The image error names every kind, java included.
  Optional lab.yaml fields, read as plain integers (a bool, a string or a float is an error):
    memory_mb       java labs only; 384..512; `Lab.memory_mb` is 384 when absent.
    cpus            java labs only; 1 or 2; `Lab.cpus` is 1 when absent.
    check_timeout_s any lab; 20..40 seconds; `Lab.check_timeout_s` is 20 when absent.
  A bad value, or memory_mb / cpus on a term or code lab, is an error of that lab; the error text
  starts with the field name and a colon ("memory_mb: ...") and the lab is not loaded.

Runtime (app.runtime)
  memory_limit_mb(lab) is lab.memory_mb for a java lab (384 by default), 256 for term, 768 for code.
  container_spec(lab, sid)["HostConfig"]: Memory == MemorySwap == memory_limit_mb * 1 MiB;
  NanoCpus == lab.cpus * 1_000_000_000 for java (1 CPU, or 2 with `cpus: 2`); term and code keep
  500_000_000. Java keeps the term runtime (runsc, CapDrop ALL, no sudo caps).
  "Image": env LF_LAB_JAVA_IMAGE, default ghcr.io/shashkist/lf-lab-java:latest. The term and code
  images do not change.

Admission (app.admission.cap_ok)
  A java lab counts the live sessions of java-image labs only and refuses at LF_MAX_JAVA (default 6,
  read per call). Term (LF_MAX_TERM, 20) and code (LF_MAX_CODE, 8) are unaffected, in both
  directions: java sessions never fill the term cap, term sessions never fill the java cap.

Check time (app.tasks)
  `_run_check` gives the runtime min(lab.check_timeout_s, time left - KILL_BOUND_S -
  DB_STEP_BOUND_S) seconds. CHECK_TIMEOUT_S stays 20.0 (the default). Whatever the lab asks, the
  request never outlives db.REQUEST_DEADLINE_S, which stays under nginx's 60 s.
"""

import asyncio
import stat
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

MB = 1024 * 1024
SID = uuid.UUID("00000000-0000-0000-0000-000000000837")
NGINX_BUDGET_S = 60.0

JAVA_ENV = ("LF_LAB_JAVA_IMAGE", "LF_LAB_TERM_IMAGE", "LF_LAB_CODE_IMAGE")
CAP_ENV = ("LF_MAX_JAVA", "LF_MAX_TERM", "LF_MAX_CODE")


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in JAVA_ENV + CAP_ENV:
        monkeypatch.delenv(name, raising=False)


# ---------------------------------------------------------------- fixtures: real lab files


def write_lab(root: Path, lab_id: str, image: str, extra: str = "") -> Path:
    """A lab through the layout the loader reads: <root>/test/<lab id>/lab.yaml. A java-image lab
    is a java-course lab (lesson 1 of module 1), the others sit in the default course."""
    d = root / "test" / lab_id
    d.mkdir(parents=True)
    where = "course: java\nmodule: 1\nlesson: 1\n" if image == "java" else "module: 1\nlesson: 5\n"
    (d / "lab.yaml").write_text(
        f"id: {lab_id}\n{where}"
        f"title:\n  en: Title {lab_id}\n  he: Title {lab_id}\n"
        f"description:\n  en: About {lab_id}.\n  he: About {lab_id}.\n"
        f"image: {image}\ntime_limit_min: 15\ninternet: false\nallow_domains: []\nsudo: false\n"
        "status: published\n"
        f"{extra}"
        "tasks:\n"
        "  - id: 01-one\n    kind: hands-on\n    checklist:\n      - en: Do it\n"
        "        he: Do it\n",
        encoding="utf-8",
    )
    for lang in ("en", "he"):
        (d / f"theory.{lang}.md").write_text(f"# Theory {lab_id}\n", encoding="utf-8")
    td = d / "tasks" / "01-one"
    td.mkdir(parents=True)
    for lang in ("en", "he"):
        (td / f"task.{lang}.md").write_text("# Task\n\nBODY\n", encoding="utf-8")
        (td / f"solution.{lang}.md").write_text("SOLUTION\n", encoding="utf-8")
        (td / f"hint.{lang}.md").write_text("HINT\n", encoding="utf-8")
    for name in ("setup.sh", "check.sh"):
        (td / name).write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (td / name).chmod((td / name).stat().st_mode | stat.S_IXUSR | stat.S_IXGRP)
    return d


def load(tmp_path: Path, image: str, extra: str = "", lab_id: str = "lab-x"):
    """(lab or None, errors) through the real loader."""
    from app.content import load_labs

    write_lab(tmp_path, lab_id, image, extra)
    result = load_labs(tmp_path)
    lab = next((lb for lb in result.labs.values() if lb.id == lab_id), None)
    errs = [e for errors in result.errors.values() for e in errors]
    return lab, errs


def loaded(tmp_path: Path, image: str, extra: str = ""):
    lab, errs = load(tmp_path, image, extra)
    assert errs == [] and lab is not None, errs
    return lab


def refused(tmp_path: Path, image: str, extra: str, field: str):
    lab, errs = load(tmp_path, image, extra)
    assert lab is None, f"{extra!r} on a {image} lab was accepted"
    assert any(e.startswith(f"{field}:") for e in errs), errs


# ---------------------------------------------------------------- criterion 1: IMAGES and fields


def test_images_gains_java():
    from app.content import IMAGES

    assert IMAGES == ("term", "code", "java")


def test_a_java_lab_loads_and_a_bad_image_error_names_java(tmp_path):
    assert loaded(tmp_path, "java").image == "java"
    lab, errs = load(tmp_path / "bad", "ruby")
    assert lab is None
    assert any(e.startswith("image:") and "java" in e and "term" in e for e in errs), errs


def test_java_defaults_are_384_mb_1_cpu_and_20_s(tmp_path):
    lab = loaded(tmp_path, "java")
    assert (lab.memory_mb, lab.cpus, lab.check_timeout_s) == (384, 1, 20)


@pytest.mark.parametrize("value", [384, 400, 512])
def test_memory_mb_in_range_is_kept(tmp_path, value):
    assert loaded(tmp_path, "java", f"memory_mb: {value}\n").memory_mb == value


@pytest.mark.parametrize("value", ["383", "513", "0", "-384", "1024", "'400'", "400.5", "true"])
def test_memory_mb_out_of_range_or_not_an_integer_is_an_error(tmp_path, value):
    refused(tmp_path, "java", f"memory_mb: {value}\n", "memory_mb")


@pytest.mark.parametrize("value", [1, 2])
def test_cpus_1_or_2_is_kept(tmp_path, value):
    assert loaded(tmp_path, "java", f"cpus: {value}\n").cpus == value


@pytest.mark.parametrize("value", ["0", "3", "-1", "'2'", "1.5", "true"])
def test_cpus_other_than_1_or_2_is_an_error(tmp_path, value):
    refused(tmp_path, "java", f"cpus: {value}\n", "cpus")


@pytest.mark.parametrize("image", ["term", "code"])
def test_memory_mb_on_a_term_or_code_lab_is_an_error(tmp_path, image):
    refused(tmp_path, image, "memory_mb: 600\n", "memory_mb")
    refused(tmp_path / "ok-range", image, "memory_mb: 400\n", "memory_mb")


@pytest.mark.parametrize("image", ["term", "code"])
def test_cpus_on_a_term_or_code_lab_is_an_error(tmp_path, image):
    refused(tmp_path, image, "cpus: 2\n", "cpus")
    refused(tmp_path / "one", image, "cpus: 1\n", "cpus")


@pytest.mark.parametrize("image", ["term", "code", "java"])
@pytest.mark.parametrize("value", [20, 30, 40])
def test_check_timeout_s_in_range_is_kept_on_any_lab(tmp_path, image, value):
    assert loaded(tmp_path, image, f"check_timeout_s: {value}\n").check_timeout_s == value


@pytest.mark.parametrize("image", ["term", "java"])
@pytest.mark.parametrize("value", ["19", "41", "0", "-20", "100", "'30'", "30.5", "true"])
def test_check_timeout_s_out_of_range_or_not_an_integer_is_an_error(tmp_path, image, value):
    refused(tmp_path, image, f"check_timeout_s: {value}\n", "check_timeout_s")


@pytest.mark.parametrize("image", ["term", "code"])
def test_check_timeout_s_defaults_to_20_on_any_lab(tmp_path, image):
    assert loaded(tmp_path, image).check_timeout_s == 20


def test_existing_term_and_code_labs_load_as_before(tmp_path):
    assert loaded(tmp_path / "a", "term").image == "term"
    assert loaded(tmp_path / "b", "code").image == "code"


# ---------------------------------------------------------------- criterion 2: container limits


def test_memory_limit_follows_the_image_kind_and_the_lab_field(tmp_path):
    from app.runtime import memory_limit_mb

    assert memory_limit_mb(loaded(tmp_path / "t", "term")) == 256
    assert memory_limit_mb(loaded(tmp_path / "c", "code")) == 768
    assert memory_limit_mb(loaded(tmp_path / "j", "java")) == 384
    assert memory_limit_mb(loaded(tmp_path / "j5", "java", "memory_mb: 512\n")) == 512
    assert memory_limit_mb(loaded(tmp_path / "j4", "java", "memory_mb: 450\n")) == 450


def test_a_default_java_lab_has_384_mb_swap_equal_and_one_cpu(tmp_path):
    from app.runtime import container_spec

    host = container_spec(loaded(tmp_path, "java"), str(SID))["HostConfig"]
    assert host["Memory"] == 384 * MB
    assert host["MemorySwap"] == host["Memory"]
    assert host["NanoCpus"] == 1_000_000_000


def test_cpus_2_gives_two_cpus(tmp_path):
    from app.runtime import container_spec

    host = container_spec(loaded(tmp_path, "java", "cpus: 2\n"), str(SID))["HostConfig"]
    assert host["NanoCpus"] == 2_000_000_000
    assert host["Memory"] == 384 * MB  # the CPU field does not touch the memory


def test_memory_mb_sets_memory_and_swap_together(tmp_path):
    from app.runtime import container_spec

    host = container_spec(loaded(tmp_path, "java", "memory_mb: 512\n"), str(SID))["HostConfig"]
    assert host["Memory"] == host["MemorySwap"] == 512 * MB
    assert host["NanoCpus"] == 1_000_000_000  # the memory field does not touch the CPU


def test_term_and_code_limits_do_not_change(tmp_path):
    from app.runtime import container_spec

    term = container_spec(loaded(tmp_path / "t", "term"), str(SID))["HostConfig"]
    code = container_spec(loaded(tmp_path / "c", "code"), str(SID))["HostConfig"]
    keys = ("Memory", "MemorySwap", "NanoCpus")
    assert tuple(term[k] for k in keys) == (256 * MB, 256 * MB, 500_000_000)
    assert tuple(code[k] for k in keys) == (768 * MB, 768 * MB, 500_000_000)


def test_a_java_container_keeps_the_lab_isolation_of_the_other_kinds(tmp_path):
    from app.runtime import container_spec

    spec = container_spec(loaded(tmp_path, "java"), str(SID))
    host = spec["HostConfig"]
    assert host["Runtime"] == "runsc"
    assert host["CapDrop"] == ["ALL"]
    assert "no-new-privileges" in host["SecurityOpt"]
    assert host["LogConfig"] == {"Type": "none"}
    assert spec["name"] == f"lab-{SID}"
    assert "/home/student" in host["Tmpfs"]


def test_the_java_image_defaults_to_the_published_one(tmp_path):
    from app.runtime import container_spec

    spec = container_spec(loaded(tmp_path, "java"), str(SID))
    assert spec["Image"] == "ghcr.io/shashkist/lf-lab-java:latest"


def test_the_java_image_comes_from_lf_lab_java_image(tmp_path, monkeypatch):
    from app.runtime import container_spec

    monkeypatch.setenv("LF_LAB_JAVA_IMAGE", "registry.example/lab-java:test")
    assert container_spec(loaded(tmp_path / "j", "java"), str(SID))["Image"] == (
        "registry.example/lab-java:test"
    )
    # the other kinds keep their own images
    assert container_spec(loaded(tmp_path / "t", "term"), str(SID))["Image"] == (
        "ghcr.io/shashkist/lf-lab-term:latest"
    )
    assert container_spec(loaded(tmp_path / "c", "code"), str(SID))["Image"] == (
        "ghcr.io/shashkist/lf-lab-code:latest"
    )


def test_the_term_and_code_images_ignore_the_java_variable(tmp_path, monkeypatch):
    from app.runtime import container_spec

    monkeypatch.setenv("LF_LAB_JAVA_IMAGE", "registry.example/lab-java:test")
    monkeypatch.setenv("LF_LAB_TERM_IMAGE", "registry.example/term:t")
    monkeypatch.setenv("LF_LAB_CODE_IMAGE", "registry.example/code:c")
    assert container_spec(loaded(tmp_path / "t", "term"), str(SID))["Image"] == (
        "registry.example/term:t"
    )
    assert container_spec(loaded(tmp_path / "c", "code"), str(SID))["Image"] == (
        "registry.example/code:c"
    )
    assert container_spec(loaded(tmp_path / "j", "java"), str(SID))["Image"] == (
        "registry.example/lab-java:test"
    )


# ---------------------------------------------------------------- criterion 3: the cap


class Pool:
    """Counts the `live` sessions (a list of lab ids) whose lab is in the id list the query is
    given, as `select count(*) ... lab_id = any($1)` would."""

    def __init__(self, live):
        self.live = list(live)

    async def fetchval(self, sql, *args):
        ids = next(a for a in args if isinstance(a, (list, tuple, set)))
        return sum(1 for lab_id in self.live if lab_id in ids)


@pytest.fixture
def kinds(tmp_path):
    labs = {}
    for lab_id, image in (
        ("java-a", "java"),
        ("java-b", "java"),
        ("term-a", "term"),
        ("code-a", "code"),
    ):
        labs[lab_id] = loaded(tmp_path / lab_id, image)
    return labs


def cap(kinds, live, lab_id):
    from app.admission import cap_ok

    return asyncio.run(cap_ok(Pool(live), kinds[lab_id], kinds))


@pytest.mark.parametrize("count", [0, 1, 5])
def test_java_sessions_below_the_default_cap_of_6_are_admitted(kinds, count):
    assert cap(kinds, ["java-a"] * count, "java-a")


@pytest.mark.parametrize("count", [6, 7, 20])
def test_the_7th_java_session_is_refused_by_the_cap(kinds, count):
    assert not cap(kinds, ["java-a"] * count, "java-a")


def test_the_java_cap_counts_every_java_lab_together(kinds):
    live = ["java-a"] * 3 + ["java-b"] * 3
    assert not cap(kinds, live, "java-a")
    assert not cap(kinds, live, "java-b")
    assert cap(kinds, ["java-a"] * 3 + ["java-b"] * 2, "java-b")


def test_lf_max_java_sets_the_cap_per_call(kinds, monkeypatch):
    live = ["java-a"] * 2
    monkeypatch.setenv("LF_MAX_JAVA", "2")
    assert not cap(kinds, live, "java-a")
    monkeypatch.setenv("LF_MAX_JAVA", "3")
    assert cap(kinds, live, "java-a")
    monkeypatch.setenv("LF_MAX_JAVA", "not-a-number")  # falls back to 6 like the other caps
    assert cap(kinds, ["java-a"] * 5, "java-a")
    assert not cap(kinds, ["java-a"] * 6, "java-a")


def test_term_sessions_do_not_fill_the_java_cap(kinds):
    assert cap(kinds, ["term-a"] * 19 + ["code-a"] * 7, "java-a")


def test_java_sessions_do_not_fill_the_term_or_code_cap(kinds):
    assert cap(kinds, ["java-a"] * 6, "term-a")
    assert cap(kinds, ["java-a"] * 6, "code-a")
    assert cap(kinds, ["java-a"] * 50, "term-a")  # even far past the java cap


def test_the_java_variable_does_not_change_the_term_or_code_cap(kinds, monkeypatch):
    monkeypatch.setenv("LF_MAX_JAVA", "1")
    assert cap(kinds, ["term-a"] * 19, "term-a")
    assert cap(kinds, ["code-a"] * 7, "code-a")


def test_the_term_and_code_variables_do_not_change_the_java_cap(kinds, monkeypatch):
    monkeypatch.setenv("LF_MAX_TERM", "1")
    monkeypatch.setenv("LF_MAX_CODE", "1")
    assert cap(kinds, ["java-a"] * 5, "java-a")


def test_the_term_and_code_caps_keep_their_defaults(kinds):
    assert cap(kinds, ["term-a"] * 19, "term-a")
    assert not cap(kinds, ["term-a"] * 20, "term-a")
    assert cap(kinds, ["code-a"] * 7, "code-a")
    assert not cap(kinds, ["code-a"] * 8, "code-a")


def test_the_cap_is_documented_in_the_deploy_env_template_when_it_lists_the_others():
    deploy = Path(__file__).resolve().parents[3] / "deploy"
    texts = {
        p: p.read_text(encoding="utf-8", errors="replace")
        for p in deploy.rglob("*")
        if p.is_file() and p.suffix in {"", ".env", ".example", ".tmpl", ".yml", ".yaml", ".sh"}
        and p.stat().st_size < 200_000
    }
    listing = [p for p, t in texts.items() if "LF_MAX_CODE" in t and "LF_MAX_TERM" in t]
    for p in listing:
        assert "LF_MAX_JAVA" in texts[p], f"{p.name} lists the term and code caps, not java"


# ---------------------------------------------------------------- criterion 4: check time budget


class Runtime:
    """Records the timeout of each exec; a script that "takes" `takes` seconds times out when the
    timeout is shorter (nothing sleeps)."""

    def __init__(self, takes=1.0):
        self.takes = takes
        self.timeouts: list[float] = []

    async def exec_script(self, name, script, timeout):
        self.timeouts.append(timeout)
        if self.takes > timeout:
            return SimpleNamespace(timed_out=True, exit_code=None, output="")
        return SimpleNamespace(timed_out=False, exit_code=0, output="")


def run_check(lab, runtime, spent=0.0):
    from app import tasks

    request = SimpleNamespace(
        state=SimpleNamespace(started=time.monotonic() - spent),
        app=SimpleNamespace(state=SimpleNamespace(pool=None, runtime=runtime)),
    )
    ctx = tasks._Ctx(request, SID, "student-key", lab, None)
    return asyncio.run(tasks._run_check(ctx, lab.tasks[0]))


def test_the_default_check_budget_is_20_s(tmp_path):
    rt = Runtime()
    run_check(loaded(tmp_path, "java"), rt)
    assert len(rt.timeouts) == 1 and rt.timeouts[0] == pytest.approx(20, abs=0.5)


def test_check_timeout_s_40_gives_the_check_40_s(tmp_path):
    rt = Runtime()
    run_check(loaded(tmp_path, "java", "check_timeout_s: 40\n"), rt)
    assert rt.timeouts[0] == pytest.approx(40, abs=0.5)


def test_check_timeout_s_applies_to_a_term_lab_too(tmp_path):
    rt = Runtime()
    run_check(loaded(tmp_path, "term", "check_timeout_s: 30\n"), rt)
    assert rt.timeouts[0] == pytest.approx(30, abs=0.5)


def test_check_timeout_s_40_lets_a_30_s_check_finish(tmp_path):
    reason, _out, ok = run_check(
        loaded(tmp_path, "java", "check_timeout_s: 40\n"), Runtime(takes=30)
    )
    assert reason is None and ok


def test_a_30_s_check_still_times_out_with_the_default_budget(tmp_path):
    reason, _out, ok = run_check(loaded(tmp_path, "java"), Runtime(takes=30))
    assert reason == "timeout" and not ok


def test_a_41_s_value_is_rejected_so_no_check_gets_more_than_40_s(tmp_path):
    refused(tmp_path, "java", "check_timeout_s: 41\n", "check_timeout_s")


@pytest.mark.parametrize("spent", [0.0, 5.0, 12.0, 25.0, 40.0])
def test_a_long_check_budget_never_pushes_the_request_past_its_deadline(tmp_path, spent):
    from app import db, tasks
    from app import runtime as rt

    runtime = Runtime()
    run_check(loaded(tmp_path, "java", "check_timeout_s: 40\n"), runtime, spent=spent)
    if not runtime.timeouts:  # no time left: refused, nothing ran
        return
    budget = runtime.timeouts[0]
    assert 0 < budget <= 40
    # time already spent + the check + the kill of a timed-out script + the database step
    worst = spent + budget + rt.KILL_BOUND_S + tasks.DB_STEP_BOUND_S
    assert worst <= db.REQUEST_DEADLINE_S + 0.5, worst
    assert worst < NGINX_BUDGET_S


def test_a_request_with_no_time_left_runs_no_check_even_with_a_long_budget(tmp_path):
    runtime = Runtime()
    reason, _out, ok = run_check(
        loaded(tmp_path, "java", "check_timeout_s: 40\n"), runtime, spent=50.0
    )
    assert runtime.timeouts == []
    assert reason == "error" and not ok


def test_task_show_and_check_worst_cases_stay_under_the_nginx_budget():
    from app import db, tasks
    from app import runtime as rt

    assert tasks.CHECK_TIMEOUT_S == 20.0  # the default is unchanged
    assert db.REQUEST_DEADLINE_S < NGINX_BUDGET_S
    show = tasks.SLOT_WAIT_S + tasks.SETUP_TIMEOUT_MAX_S + rt.KILL_BOUND_S + tasks.DB_STEP_BOUND_S
    assert show < NGINX_BUDGET_S, show
    longest_check = tasks.SLOT_WAIT_S + 40.0 + rt.KILL_BOUND_S + tasks.DB_STEP_BOUND_S
    assert longest_check < NGINX_BUDGET_S, longest_check
