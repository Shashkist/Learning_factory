"""Acceptance tests for issue #815 (on D202, D217, D223, D226, D204): the `docker` gate fails a PR
whose docker shard used more than 75 % of the shard time budget.

Interface pinned here (the implementer builds to it)

scripts/ci/docker_shards_gate.py <dir> [--budget-seconds N] [--headroom-percent P]
  Measured time of a shard = the `time` attribute of its pytest JUnit report: the testsuite
  element(s) of docker-acceptance.xml (the root when it is a testsuite, else the testsuite
  children of the testsuites wrapper; several children are summed).
  Budget N defaults to 2400 (the 40-minute timeout of the shard step); headroom P defaults to 25.
  Limit = N * (100 - P) / 100 (1800 by default). A shard fails when its time is MORE than the
  limit; exactly the limit passes. A report with no readable `time` is refused.
  A refusal is one line `FAIL: ...` that names `shard <k>`, the seconds measured and the limit,
  and says what to do: "repack" (refresh scripts/ci/docker_shard_times.json) and "add a shard".
  The existing checks (presence, manifests, junit_gate, file coverage) stay.
ci.yml: the step of job `docker-gate` that runs the gate script writes
  `python3 scripts/ci/docker_shards_gate.py docker-shards --budget-seconds <N>` with a literal
  integer N equal to 60 x the minutes of the `timeout ... <n>m` in front of pytest in job
  `docker`, so changing one without the other fails.

The numbers of the real run this was shaped from (main CI, one shard artifact): the report root is
<testsuites name="pytest tests"> holding one <testsuite name="pytest" errors failures skipped
tests time timestamp hostname>. No Docker, no network, only fake data.
"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = next(
    p for p in Path(__file__).resolve().parents if (p / "labs").is_dir() or (p / ".git").exists()
)
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
GATE = REPO_ROOT / "scripts" / "ci" / "docker_shards_gate.py"
SHARDS = 8
BUDGET = 2400
LIMIT = 1800
FILES = {f"tests/acceptance/test_s{k}.py": k for k in range(1, SHARDS + 1)}


def _case(path: str) -> str:
    cls = path[:-3].replace("/", ".")
    return f'<testcase classname="{cls}" name="test_x" time="0.01"/>'


def _suite(k: int, time: str | None, tests: int = 1) -> str:
    # the attributes of a real pytest report, in its order
    t = f' time="{time}"' if time is not None else ""
    return (f'<testsuite name="pytest" errors="0" failures="0" skipped="0" tests="{tests}"{t} '
            'timestamp="2026-12-02T19:57:35.256751+00:00" hostname="runnervm5g69j">'
            f'{_case(f"tests/acceptance/test_s{k}.py")}</testsuite>')


def _wrapped(k: int, time: str | None) -> str:
    return ('<?xml version="1.0" encoding="utf-8"?><testsuites name="pytest tests">'
            f'{_suite(k, time)}</testsuites>')


def _tree(root: Path, times: dict[int, str | None] | None = None, *, skip: set[int] = frozenset(),
          raw: dict[int, str] | None = None) -> Path:
    """Eight shards at 1000 s each, except where `times` or `raw` (a whole report) says else."""
    out = root / "artifacts"
    for k in range(1, SHARDS + 1):
        if k in skip:
            continue
        d = out / f"docker-shard-{k}"
        d.mkdir(parents=True)
        report = (raw or {}).get(k) or _wrapped(k, (times or {}).get(k, "1000.0"))
        (d / "docker-acceptance.xml").write_text(report, encoding="utf-8")
        (d / "docker-shard-manifest.json").write_text(
            json.dumps({"shard": k, "shards": SHARDS, "files": FILES}), encoding="utf-8")
    return out


def _gate(tree: Path, *flags: str):
    return subprocess.run([sys.executable, "-I", str(GATE), str(tree), *flags],
                          capture_output=True, text=True, timeout=60)


def _refusal(res, *, shard: int, seconds: str) -> str:
    """The one FAIL line about the time of `shard`; asserts it carries the advice."""
    out = res.stdout + res.stderr
    assert res.returncode != 0, f"a shard over its limit passed:\n{out}"
    lines = [ln for ln in res.stdout.splitlines()
             if ln.startswith("FAIL: ") and re.search(rf"\bshard {shard}\b", ln)
             and seconds in ln]
    assert lines, f"no FAIL line naming shard {shard} and {seconds}:\n{out}"
    return lines[0].lower()


# ---------------------------------------------------------------------------- criterion 1


def test_shards_under_the_limit_pass_with_the_budget_given(tmp_path):
    tree = _tree(tmp_path, {1: "1799.9", 4: "1500", 8: "100"})
    res = _gate(tree, "--budget-seconds", str(BUDGET))
    assert res.returncode == 0, res.stdout + res.stderr
    assert "FAIL" not in res.stdout


def test_a_shard_over_75_percent_fails_and_names_the_shard_its_seconds_and_the_limit(tmp_path):
    tree = _tree(tmp_path, {4: "1900"})
    res = _gate(tree, "--budget-seconds", str(BUDGET))
    line = _refusal(res, shard=4, seconds="1900")
    assert "1800" in line, f"the limit is not named: {line}"
    assert not [ln for ln in res.stdout.splitlines() if re.search(r"shard [^4]\b.*1000", ln)], \
        "a shard within its limit was named"


def test_the_default_budget_is_40_minutes_so_the_flag_may_be_left_out(tmp_path):
    res = _gate(_tree(tmp_path, {2: "1900"}))
    _refusal(res, shard=2, seconds="1900")


def test_exactly_75_percent_passes_and_anything_more_fails(tmp_path):
    ok = _gate(_tree(tmp_path / "a", {3: "1800"}), "--budget-seconds", str(BUDGET))
    assert ok.returncode == 0, "exactly 75 % must pass (more than 75 % fails)\n" + ok.stdout
    bad = _gate(_tree(tmp_path / "b", {3: "1800.5"}), "--budget-seconds", str(BUDGET))
    _refusal(bad, shard=3, seconds="1800.5")


def test_the_limit_follows_the_budget_given(tmp_path):
    tree = _tree(tmp_path, {5: "1000"})  # 1000 of 1200 is 83 %; 1000 of 2400 is 42 %
    assert _gate(tree, "--budget-seconds", "2400").returncode == 0
    _refusal(_gate(tree, "--budget-seconds", "1200"), shard=5, seconds="1000")


def test_the_headroom_percent_flag_moves_the_limit(tmp_path):
    tree = _tree(tmp_path, {6: "1500"})  # 1500 > 50 % of 2400, < 75 %
    assert _gate(tree, "--budget-seconds", "2400").returncode == 0
    res = _gate(tree, "--budget-seconds", "2400", "--headroom-percent", "50")
    _refusal(res, shard=6, seconds="1500")


def test_several_shards_over_the_limit_are_each_named(tmp_path):
    res = _gate(_tree(tmp_path, {1: "1850", 7: "2100"}), "--budget-seconds", str(BUDGET))
    _refusal(res, shard=1, seconds="1850")
    _refusal(res, shard=7, seconds="2100")


# ---------------------------------------------------------------------------- criterion 2


def test_the_refusal_says_to_repack_and_to_add_a_shard_on_its_own_line(tmp_path):
    res = _gate(_tree(tmp_path, {4: "1900"}), "--budget-seconds", str(BUDGET))
    line = _refusal(res, shard=4, seconds="1900")
    assert "repack" in line, line
    assert "add a shard" in line, line
    assert "docker_shard_times" in line, f"the table to refresh is not named: {line}"


# ---------------------------------------------------------------------------- how time is read


def test_a_bare_testsuite_root_is_measured_too(tmp_path):
    raw = {4: '<?xml version="1.0" encoding="utf-8"?>' + _suite(4, "1900")}
    res = _gate(_tree(tmp_path, raw=raw), "--budget-seconds", str(BUDGET))
    _refusal(res, shard=4, seconds="1900")


def test_testsuites_with_several_suites_are_summed(tmp_path):
    two = ('<?xml version="1.0" encoding="utf-8"?><testsuites name="pytest tests">'
           + _suite(4, "1000") + _suite(4, "900") + "</testsuites>")
    res = _gate(_tree(tmp_path, raw={4: two}), "--budget-seconds", str(BUDGET))
    _refusal(res, shard=4, seconds="1900")


def test_the_time_of_the_testsuites_wrapper_is_not_what_counts(tmp_path):
    wrap = ('<?xml version="1.0" encoding="utf-8"?><testsuites name="pytest tests" time="9999">'
            + _suite(4, "1000") + "</testsuites>")
    res = _gate(_tree(tmp_path, raw={4: wrap}), "--budget-seconds", str(BUDGET))
    assert res.returncode == 0, res.stdout + res.stderr


def test_a_report_without_a_time_attribute_is_refused(tmp_path):
    res = _gate(_tree(tmp_path, {4: None}), "--budget-seconds", str(BUDGET))
    out = res.stdout + res.stderr
    assert res.returncode != 0, f"a report with no time passed:\n{out}"
    assert [ln for ln in res.stdout.splitlines()
            if ln.startswith("FAIL: ") and re.search(r"\bshard 4\b", ln)
            and "time" in ln.lower()], out


@pytest.mark.parametrize("bad", ["", "soon", "nan", "-5"])
def test_a_report_with_an_unreadable_time_is_refused(tmp_path, bad):
    res = _gate(_tree(tmp_path, {4: bad}), "--budget-seconds", str(BUDGET))
    out = res.stdout + res.stderr
    assert res.returncode != 0, f"time={bad!r} passed:\n{out}"
    assert re.search(r"^FAIL: .*shard 4", res.stdout, re.M), out


# ---------------------------------------------------------------------------- old checks stay


def test_a_missing_shard_still_fails_when_every_time_is_fine(tmp_path):
    res = _gate(_tree(tmp_path, skip={8}), "--budget-seconds", str(BUDGET))
    assert res.returncode != 0, res.stdout + res.stderr
    assert re.search(r"^FAIL: ", res.stdout, re.M), res.stdout


def test_a_failing_case_still_fails_when_every_time_is_fine(tmp_path):
    bad = _wrapped(2, "10").replace('failures="0"', 'failures="1"').replace(
        'name="test_x" time="0.01"/>',
        'name="test_x" time="0.01"><failure message="b"/></testcase>')
    res = _gate(_tree(tmp_path, raw={2: bad}), "--budget-seconds", str(BUDGET))
    assert res.returncode != 0, res.stdout + res.stderr


def test_an_unknown_flag_or_a_budget_that_is_not_a_number_is_not_a_silent_pass(tmp_path):
    tree = _tree(tmp_path, {4: "1900"})
    assert _gate(tree, "--budget-seconds", "lots").returncode != 0
    assert _gate(tree, "--budget-seconds", "0").returncode != 0


# ---------------------------------------------------------------------------- ci.yml wiring


def _jobs() -> dict:
    return yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]


def _shard_timeout_seconds() -> int:
    runs = [s["run"] for s in _jobs()["docker"]["steps"]
            if "-m docker" in (s.get("run") or "") and "tests/acceptance" in (s.get("run") or "")]
    assert len(runs) == 1, runs
    line = " ".join(ln for ln in runs[0].replace("\\\n", " ").splitlines()
                    if "pytest" in ln and not ln.strip().startswith("#"))
    m = re.search(r"\btimeout\b.*?\s(\d+)m\b", line[:line.index("pytest")])
    assert m, f"no `timeout ... <n>m` in front of pytest: {line}"
    return int(m.group(1)) * 60


def _gate_run() -> str:
    runs = [s["run"] for s in _jobs()["docker-gate"]["steps"]
            if "docker_shards_gate.py" in (s.get("run") or "")]
    assert len(runs) == 1, "want one step running docker_shards_gate.py"
    assert not re.search(r"^\s*(export\s+)?HEADROOM=", runs[0], re.M), \
        "the headroom must come from the env of the step, not be assigned in shell"
    return runs[0].replace("\\\n", " ")


def test_the_gate_step_passes_a_budget_as_a_literal_number_of_seconds():
    m = re.search(r"docker_shards_gate\.py\s+\S+\s+--budget-seconds[ =](\d+)\b", _gate_run())
    assert m, f"want `docker_shards_gate.py <dir> --budget-seconds <N>`:\n{_gate_run()}"


def test_the_gate_budget_equals_the_shard_step_timeout():
    m = re.search(r"--budget-seconds[ =](\d+)\b", _gate_run())
    assert m, f"no --budget-seconds in the gate step:\n{_gate_run()}"
    assert int(m.group(1)) == _shard_timeout_seconds(), \
        "the budget of the gate and the timeout of the shard step must change together"


def test_the_budget_of_this_exam_is_the_one_in_ci_yml():
    assert _shard_timeout_seconds() == BUDGET, \
        "the shard timeout changed: update BUDGET and LIMIT of this exam with it"
    assert LIMIT == BUDGET * 3 // 4


# ---------------------------------------------------------------------------- per-event headroom
# D235 amendment 1: 25 % on pull_request, 0 on every other event, so a noisy shard on main
# never holds Deploy. The flag value may be a literal, or `$NAME` / `${NAME}` read from the env
# of the step, the job or the workflow; an env value may be a `${{ ... }}` expression of
# `github.event_name` with ==, !=, &&, || and quoted strings. Line continuations and layout are
# free; a `${{ }}` written straight into `run`, or a shell assignment of HEADROOM, is not supported.

EVENTS = ("pull_request", "push", "workflow_dispatch", "schedule", "merge_group")


def _eval_expr(value, event: str) -> str:
    text = str(value).strip()
    m = re.fullmatch(r"\$\{\{(.*)\}\}", text, re.S)
    if not m:
        return text
    py = m.group(1).strip().replace("&&", " and ").replace("||", " or ")
    py = re.sub(r"!(?!=)", " not ", py).replace("github.event_name", "EVENT")
    tree = ast.parse(py, mode="eval")

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            assert n.id == "EVENT", f"unsupported name: {n.id}"
            return event
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            return not ev(n.operand)
        if isinstance(n, ast.BoolOp):
            vals = [ev(v) for v in n.values]
            if isinstance(n.op, ast.And):
                return next((v for v in vals if not v), vals[-1])
            return next((v for v in vals if v), vals[-1])
        if isinstance(n, ast.Compare) and len(n.ops) == 1 \
                and isinstance(n.ops[0], (ast.Eq, ast.NotEq)):
            a, b = ev(n.left), ev(n.comparators[0])
            if isinstance(a, str) and isinstance(b, str):  # GitHub compares strings caselessly
                a, b = a.lower(), b.lower()
            return (a == b) == isinstance(n.ops[0], ast.Eq)
        raise AssertionError(f"unsupported expression: {py}")

    return str(ev(tree)).strip()


def _headroom_for(event: str) -> str:
    cfg = yaml.safe_load(CI.read_text(encoding="utf-8"))
    job = cfg["jobs"]["docker-gate"]
    step = next(s for s in job["steps"] if "docker_shards_gate.py" in (s.get("run") or ""))
    run = _gate_run()
    m = re.search(r"docker_shards_gate\.py[^\n|;&]*?--headroom-percent[ =]\"?'?([^\s\"']+)", run)
    assert m, f"the gate step must pass --headroom-percent:\n{run}"
    raw = m.group(1)
    v = re.fullmatch(r"\$\{?(\w+)\}?", raw)
    if not v:
        return raw
    name = v.group(1)
    for env in (step.get("env"), job.get("env"), cfg.get("env")):
        if env and name in env:
            return _eval_expr(env[name], event)
    raise AssertionError(f"--headroom-percent reads ${name}, which no env defines")


def test_the_gate_step_passes_a_headroom_percent_to_the_gate_script():
    assert _headroom_for("pull_request") != ""


def test_a_pull_request_gets_a_headroom_of_25_percent():
    assert _headroom_for("pull_request") == "25"


def test_a_push_to_main_gets_no_headroom():
    assert _headroom_for("push") == "0"


@pytest.mark.parametrize("event", [e for e in EVENTS if e != "pull_request"])
def test_every_event_but_pull_request_gets_no_headroom(event):
    assert _headroom_for(event) == "0"


def _run_for(event: str, tree: Path):
    """The gate script run with the budget and the headroom ci.yml gives for `event`."""
    budget = re.search(r"--budget-seconds[ =](\d+)\b", _gate_run()).group(1)
    return _gate(tree, "--budget-seconds", budget, "--headroom-percent", _headroom_for(event))


def test_with_no_headroom_a_2000_second_shard_passes(tmp_path):
    res = _gate(_tree(tmp_path, {3: "2000"}), "--budget-seconds", "2400", "--headroom-percent", "0")
    assert res.returncode == 0, res.stdout + res.stderr


def test_with_no_headroom_exactly_the_budget_passes(tmp_path):
    res = _gate(_tree(tmp_path, {3: "2400"}), "--budget-seconds", "2400", "--headroom-percent", "0")
    assert res.returncode == 0, res.stdout + res.stderr


def test_with_no_headroom_a_shard_over_the_budget_fails_with_the_fail_line(tmp_path):
    res = _gate(_tree(tmp_path, {3: "2400.5"}), "--budget-seconds", "2400",
                "--headroom-percent", "0")
    _refusal(res, shard=3, seconds="2400.5")


def test_a_push_to_main_runs_the_gate_with_a_limit_of_2400_seconds(tmp_path):
    ok = _run_for("push", _tree(tmp_path / "a", {2: "2000"}))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    over = _run_for("push", _tree(tmp_path / "b", {2: "2400.5"}))
    _refusal(over, shard=2, seconds="2400.5")


def test_a_pull_request_runs_the_gate_with_a_limit_of_1800_seconds(tmp_path):
    ok = _run_for("pull_request", _tree(tmp_path / "a", {2: "1800"}))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    over = _run_for("pull_request", _tree(tmp_path / "b", {2: "2000"}))
    _refusal(over, shard=2, seconds="2000")
