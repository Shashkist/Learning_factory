"""Exam for #611 (D163), criterion 3 only: ci_paths counts both sides of a rename.

The gate-side cases of this exam were retired with the ported merge gate (#739, D208); the
rename cases stay because scripts/ci_paths.py is still in this repository. Real git repos in a
temp folder, NO NETWORK.
"""

import importlib.util
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def _import(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(cwd, *args):
    cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
           "-c", "commit.gpgsign=false", *args]
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _moved(tmp_path, monkeypatch, src, dst):
    _git(tmp_path, "init", "-q")
    (tmp_path / src).parent.mkdir(parents=True)
    (tmp_path / src).write_text("".join(f"line {i}\n" for i in range(40)), encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "one")
    first = _git(tmp_path, "rev-parse", "HEAD")
    (tmp_path / dst).parent.mkdir(parents=True, exist_ok=True)
    _git(tmp_path, "mv", src, dst)
    _git(tmp_path, "commit", "-q", "-m", "two")
    monkeypatch.chdir(tmp_path)
    return first, _git(tmp_path, "rev-parse", "HEAD")


def _ci_paths():
    return _import(ROOT / "scripts" / "ci_paths.py", "ci_paths_for_611")


@pytest.mark.parametrize("src", ["labs/manager/app/thing.py", "labs/web/src/app.tsx"])
def test_moving_a_file_out_of_a_heavy_folder_is_heavy(tmp_path, monkeypatch, src):
    first, head = _moved(tmp_path, monkeypatch, src, "docs/moved.txt")
    assert _ci_paths().is_heavy(first, head) is True


def test_moving_a_file_between_light_folders_is_not_heavy(tmp_path, monkeypatch):
    first, head = _moved(tmp_path, monkeypatch, "docs/a.txt", "scripts/a.txt")
    assert _ci_paths().is_heavy(first, head) is False

