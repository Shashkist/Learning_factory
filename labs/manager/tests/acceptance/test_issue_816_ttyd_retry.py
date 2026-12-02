"""Exam for #816: the ttyd download in the lab image build survives a failed release fetch.

Static (no Docker, no network). Pinned contract, in `labs/images/term/Dockerfile`:

1. The RUN instruction that downloads ttyd with curl retries on HTTP error answers
   (`--retry-all-errors`), with a retry count of at least 5. Backoff: no fixed
   `--retry-delay` is required (curl's default doubling backoff applies); if one is given
   it must be a positive number of seconds.
2. `-f` / `--fail` stays, so an error page is never saved as the binary, and the fetch
   stays bounded by `--max-time`.
3. The fetch is not made fault-tolerant by swallowing its exit code, and the SHA-256 check
   of /usr/local/bin/ttyd (`sha256sum -c`) follows the download in the same RUN instruction.
4. The URL still pins `${TTYD_VERSION}` and the digest still comes from `${TTYD_SHA256}`.

One image build per CI run is #228's area and is not asked for here.
"""

from __future__ import annotations

import re
import shlex

import lab_image
import pytest

DOCKERFILE = lab_image.IMAGE_DIR / "Dockerfile"
BINARY = "/usr/local/bin/ttyd"


def _run_instructions() -> list[str]:
    """Logical RUN instructions: backslash continuations joined, whitespace collapsed."""
    assert DOCKERFILE.is_file(), f"{DOCKERFILE} is missing"
    text = re.sub(r"\\[ \t]*\r?\n", " ", DOCKERFILE.read_text(encoding="utf-8"))
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines()]
    return [ln for ln in lines if ln.startswith("RUN ")]


def _ttyd_run() -> str:
    steps = [
        r for r in _run_instructions() if "curl -" in r and "releases/download" in r and "ttyd" in r
    ]
    assert len(steps) == 1, "expected exactly one RUN instruction that downloads ttyd with curl"
    return steps[0]


def _curl_args() -> list[str]:
    """Tokens of the ttyd curl command (from `curl` up to the next shell operator)."""
    run = _ttyd_run()
    tokens = shlex.split(run, posix=True)
    start = next(i for i, t in enumerate(tokens) if t == "curl" and tokens[i + 1].startswith("-"))
    args: list[str] = []
    for tok in tokens[start + 1 :]:
        if tok in ("&&", "||", ";", "|"):
            break
        args.append(tok)
    return args


def _short_flags(args: list[str]) -> str:
    return "".join(a[1:] for a in args if re.fullmatch(r"-[A-Za-z]+", a))


def _value(args: list[str], name: str) -> str | None:
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return None


def test_ttyd_fetch_retries_on_http_error_answers():
    assert "--retry-all-errors" in _curl_args(), (
        "plain --retry does not retry an HTTP error answer (curl exit 22); add --retry-all-errors"
    )


def test_ttyd_fetch_retry_count_is_at_least_five():
    count = _value(_curl_args(), "--retry")
    assert count is not None, "the ttyd curl needs --retry <n>"
    assert count.isdigit() and int(count) >= 5, f"--retry must be at least 5, got {count!r}"


def test_ttyd_fetch_retry_delay_is_sane_when_given():
    delay = _value(_curl_args(), "--retry-delay")
    if delay is None:
        pytest.skip("no fixed delay: curl's default doubling backoff applies (allowed)")
    assert delay.isdigit() and int(delay) >= 1, (
        f"--retry-delay must be a positive number, got {delay!r}"
    )


def test_ttyd_fetch_keeps_fail_on_http_error():
    args = _curl_args()
    assert "--fail" in args or "f" in _short_flags(args), (
        "-f/--fail must stay so an error page is never saved as the binary"
    )


def test_ttyd_fetch_stays_bounded_by_max_time():
    value = _value(_curl_args(), "--max-time")
    assert value is not None and value.isdigit() and int(value) > 0, "keep a --max-time bound"


def test_ttyd_fetch_writes_the_binary_to_the_checked_path():
    assert _value(_curl_args(), "-o") == BINARY or _value(_curl_args(), "--output") == BINARY


def test_ttyd_fetch_exit_code_is_not_swallowed():
    run = _ttyd_run()
    download = run.split("sha256sum", 1)[0]
    assert "|| true" not in download and "|| :" not in download, "do not mask a failed download"
    assert "set +e" not in run


def test_sha256_check_follows_the_download_in_the_same_run_instruction():
    run = _ttyd_run()
    curl_at = run.index("curl -")
    check = re.search(r"sha256sum\s+-c\b", run)
    assert check, "the RUN instruction that downloads ttyd must run `sha256sum -c`"
    assert check.start() > curl_at, "the checksum must be verified after the download"
    check_line = run[run.rfind("echo", 0, check.start()) : check.end()]
    assert BINARY in check_line, f"the checksum line must name {BINARY}"
    assert "${TTYD_SHA256}" in check_line, "the digest must come from ${TTYD_SHA256}"
    # chained with && so a failed download or a bad digest fails the build
    between = run[curl_at : check.start()]
    assert "&&" in between and ";" not in re.sub(r'"[^"]*"', "", between)


def test_url_still_pins_ttyd_version():
    run = _ttyd_run()
    assert "https://github.com/tsl0922/ttyd/releases/download/${TTYD_VERSION}/" in run
    text = DOCKERFILE.read_text(encoding="utf-8")
    assert re.search(r"^ARG TTYD_VERSION=\d+\.\d+\.\d+\s*$", text, re.M)
    assert re.search(r"^ARG TTYD_SHA256=[0-9a-f]{64}\s*$", text, re.M)
