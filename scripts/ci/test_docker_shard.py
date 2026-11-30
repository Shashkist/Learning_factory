import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from docker_shard import parse, partition
from docker_shards_gate import _file_of


def test_parse_accepts_k_of_n_only():
    assert parse("2/4") == (2, 4)
    for bad in ("", "0/4", "5/4", "1/0", "1/4/4", "a/b", "4"):
        with pytest.raises(pytest.UsageError, match="LF_DOCKER_SHARD"):
            parse(bad)


def test_partition_packs_largest_first_ties_to_lowest_shard():
    counts = {"a.py": 5, "b.py": 3, "c.py": 3, "d.py": 2, "e.py": 1}
    assert partition(counts, 4) == {"a.py": 1, "b.py": 2, "c.py": 3, "d.py": 4, "e.py": 4}


def test_file_of_strips_class_names_and_prefers_known_files():
    case = {"classname": "tests.acceptance.test_a.TestX"}
    assert _file_of(case, set()) == "tests/acceptance/test_a.py"
    assert _file_of({"classname": "t.test_b"}, {"t/test_b.py"}) == "t/test_b.py"
    assert _file_of({"classname": "x", "file": "p/q.py"}, set()) == "p/q.py"


def test_partition_weighs_by_seconds_when_a_table_is_given():
    counts = {"a.py": 1, "b.py": 10, "c.py": 10}
    assert partition(counts, 2) == {"b.py": 1, "c.py": 2, "a.py": 1}
    # a.py is heavy by seconds; the two unlisted files (10 cases x 4 s) share the other shard
    assert partition(counts, 2, {"a.py": 100.0}, 4.0) == {"a.py": 1, "b.py": 2, "c.py": 2}


def test_partition_without_table_or_per_case_is_plain_counts():
    counts = {"a.py": 5, "b.py": 3, "c.py": 3, "d.py": 2, "e.py": 1}
    assert partition(counts, 4, {"a.py": 1.0}, None) == partition(counts, 4)
    assert partition(counts, 4, None, 4.0) == partition(counts, 4)
    assert partition(counts, 4, {}, 7.5) == partition(counts, 4)


def test_load_times_reads_named_file_and_rejects_bad_ones(tmp_path, monkeypatch):
    import docker_shard

    good = tmp_path / "t.json"
    good.write_text('{"seconds_per_case": 2, "files": {"a.py": 5}}', encoding="utf-8")
    monkeypatch.setenv("LF_DOCKER_SHARD_TIMES", str(good))
    assert docker_shard.load_times() == ({"a.py": 5.0}, 2.0)
    for text in ("{", "[]", '{"files": {}}'):
        good.write_text(text, encoding="utf-8")
        with pytest.raises(pytest.UsageError, match="LF_DOCKER_SHARD_TIMES"):
            docker_shard.load_times()
    monkeypatch.setenv("LF_DOCKER_SHARD_TIMES", str(tmp_path / "missing.json"))
    with pytest.raises(pytest.UsageError, match="LF_DOCKER_SHARD_TIMES"):
        docker_shard.load_times()


def test_load_times_rejects_non_positive_or_non_finite_numbers(tmp_path, monkeypatch):
    import docker_shard

    bad = tmp_path / "t.json"
    monkeypatch.setenv("LF_DOCKER_SHARD_TIMES", str(bad))
    for text in (
        '{"seconds_per_case": 0, "files": {}}',
        '{"seconds_per_case": -1, "files": {}}',
        '{"seconds_per_case": NaN, "files": {}}',
        '{"seconds_per_case": Infinity, "files": {}}',
        '{"seconds_per_case": 2, "files": {"a.py": -1}}',
        '{"seconds_per_case": 2, "files": {"a.py": NaN}}',
        '{"seconds_per_case": 2, "files": {"a.py": Infinity}}',
    ):
        bad.write_text(text, encoding="utf-8")
        with pytest.raises(pytest.UsageError, match="LF_DOCKER_SHARD_TIMES.*t.json"):
            docker_shard.load_times()


def test_absent_files_pack_proportionally_to_counts_for_any_per_case():
    counts = {f"f{i}.py": c for i, c in enumerate([7, 7, 5, 5, 5, 3, 3, 2, 2, 1, 1])}
    for per_case in (4.0, 4.1, 4.2, 0.3, 3.7):
        assert partition(counts, 3, {}, per_case) == partition(counts, 3)


def test_times_script_takes_the_max_per_file_across_reports(tmp_path):
    from docker_shard_times import build

    for k, secs in ((1, (1.0, 1.0)), (2, (5.0,))):
        d = tmp_path / f"docker-shard-{k}"
        d.mkdir()
        cases = "".join(f'<testcase classname="t.test_a" time="{s}"/>' for s in secs)
        (d / "docker-acceptance.xml").write_text(
            f"<testsuites><testsuite>{cases}</testsuite></testsuites>", encoding="utf-8"
        )
    assert build(tmp_path) == {"seconds_per_case": 5.0, "files": {"t/test_a.py": 5.0}}


def test_times_script_sums_seconds_per_file_and_averages_per_case(tmp_path):
    from docker_shard_times import build

    d = tmp_path / "x" / "docker-shard-1"
    d.mkdir(parents=True)
    (d / "docker-acceptance.xml").write_text(
        "<testsuites><testsuite>"
        '<testcase classname="tests.acceptance.test_a.TestX" time="1.04"/>'
        '<testcase classname="tests.acceptance.test_a" time="2.0"/>'
        '<testcase classname="tests.acceptance.test_b" time="3.0"/>'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    assert build(tmp_path) == {
        "seconds_per_case": 2.0,
        "files": {"tests/acceptance/test_a.py": 3.0, "tests/acceptance/test_b.py": 3.0},
    }
