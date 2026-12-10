#!/bin/sh
# Task 06-cleanup: ~/cleanup.py --days N [--dry-run] DIR deletes the files more than N days old.
# D52, D191: root decides. The student's script runs only as student (setpriv), under timeout, with no stdin,
# on new hidden fixtures this check builds with random names, sizes and dates in a temp folder (never in the
# home folder, which stays as it was; HOME points at the temp folder during the runs). Its stdout and stderr go
# to files capped by ulimit inside the producing process and are read back through head -c, so a flood or one
# huge line cannot grow anything or stall the check. After each run the check stops what the script left
# behind and lists the resulting tree, as student; root compares that tree (or the printed lines) with its own
# expected result. Nothing the script prints is trusted as a verdict. Runs are bounded (3 s each, no new run
# after 8 s) so the whole check stays well under the manager's 20 s.
out=$(python3 -I - <<'PY'
import calendar
import hashlib
import json
import os
import pwd
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

NAME = "cleanup.py"
SCRIPT = "/home/student/" + NAME
N = 5
NFIX = 2
LIMIT = 3
CUTOFF = 8
DAY = 86400
T0 = time.time()
rng = random.Random(os.urandom(16))
ST = pwd.getpwnam("student")
ENV_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
AS = ["setpriv", "--reuid", str(ST.pw_uid), "--regid", str(ST.pw_gid), "--clear-groups"]
POOL = ["pdf", "jpg", "txt", "mp3", "zip", "csv", "png", "md", "gz", "iso", "docx", "mp4",
        "log", "py", "json", "html", "xml", "bin", "odt", "xls"]
STATE = {"dead": False}
FAILS = {}
BASE = IO = ""

# Runs as student: the student's script, on a stdout/stderr that go to capped files (ulimit -f), under timeout,
# with no stdin. The facts printed here are bytes counts and a cleaned copy of the head of the output; root
# parses them and decides.
RUN_SH = r'''
IO=$1; S=$2; shift 2
ulimit -f 512
cd "$IO" || exit 0
rm -f "$IO/out" "$IO/err" "$IO/rc"
timeout -k 1 3 sh -c 'ulimit -v 98304 2>/dev/null; python3 -I -B "$@" </dev/null >"$0/out" 2>"$0/err"; echo $? >"$0/rc"' "$IO" "$S" "$@"
rc=
if [ -f "$IO/rc" ] && [ ! -L "$IO/rc" ]; then rc=$(head -c 12 "$IO/rc" | tr -cd '0-9'); fi
sz=0
if [ -f "$IO/out" ] && [ ! -L "$IO/out" ]; then sz=$(wc -c <"$IO/out" | tr -cd '0-9'); fi
printf 'RC %s\n' "$rc"
printf 'SZ %s\n' "$sz"
printf 'OUT '
if [ -f "$IO/out" ] && [ ! -L "$IO/out" ]; then head -c 65536 "$IO/out" | tr -c '[:print:]\n\t' '?' | tr '\n' '\001'; fi
printf '\n'
'''

# Runs as student, trusted code of the check: writes the fixture the spec describes.
BUILD = r'''
import json, os, sys, time
spec = json.load(open(sys.argv[1]))
root = sys.argv[2]
for rel in spec["dirs"]:
    os.makedirs(os.path.join(root, rel), exist_ok=True)
for rel, body, ts in spec["files"]:
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(body if isinstance(body, str) else "a" * body)
    now = time.time()
    # the access time never equals the change time: a script that judges by it must be told apart
    os.utime(p, (now if now - ts > 3600 else now - 400 * 86400, ts))
for rel, ts in sorted(spec["dirtimes"].items(), key=lambda kv: -kv[0].count("/")):
    os.utime(os.path.join(root, rel), (ts, ts))
'''

# Runs as student after each run: stops what the script left behind (only processes that started after the
# check began and have no terminal, so the student's own shell is never touched), then lists the tree.
AFTER = r'''
import hashlib, json, os, stat, sys
marker = int(sys.argv[1])
root = sys.argv[2]
me = os.getpid()
uid = os.getuid()


def started(pid):
    data = open("/proc/%s/stat" % pid).read()
    f = data[data.rindex(")") + 2:].split()
    return f[0], int(f[4]), int(f[19])


killed = 0
try:
    mine = started(me)[2]
except (OSError, ValueError, IndexError):
    mine = -1
if marker > 0 and mine >= marker:
    for name in os.listdir("/proc"):
        if not name.isdigit() or int(name) == me:
            continue
        try:
            if os.stat("/proc/" + name).st_uid != uid:
                continue
            state, tty, begin = started(name)
            if state == "Z" or tty != 0 or begin < marker:
                continue
            os.kill(int(name), 9)
            killed += 1
        except (OSError, ValueError, IndexError):
            pass
tree = {}


def walk(d, rel):
    try:
        entries = list(os.scandir(d))
    except OSError:
        return
    for e in entries:
        r = rel + e.name
        if len(tree) > 4000 or len(r) > 300:
            continue
        try:
            st = e.stat(follow_symlinks=False)
        except OSError:
            continue
        if stat.S_ISDIR(st.st_mode):
            tree[r] = ["d", int(st.st_mtime)]
            walk(e.path, r + "/")
        elif stat.S_ISREG(st.st_mode):
            h = "-"
            if st.st_size <= 2000000:
                try:
                    fd = os.open(e.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                    with os.fdopen(fd, "rb") as fh:
                        h = hashlib.sha1(fh.read()).hexdigest()
                except OSError:
                    h = "?"
            tree[r] = ["f", int(st.st_mtime), st.st_size, h]
        else:
            tree[r] = ["o", 0]


walk(root, "")
print(json.dumps({"killed": killed, "tree": tree}))
'''


def student(args, timeout):
    env = ["env", "-i", "PATH=" + ENV_PATH, "LC_ALL=C.UTF-8", "HOME=" + IO, "TMPDIR=" + IO]
    try:
        p = subprocess.run(AS + env + args, stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=timeout, cwd="/")
        return p.returncode, p.stdout.decode("latin-1")
    except (subprocess.TimeoutExpired, OSError):
        return None, ""


def start_of_driver():
    try:
        return int(open("/proc/self/stat").read().rsplit(")", 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return 0


MARKER = start_of_driver()
USED = set()
FIRST = [0]
SEEN = ("old", "docs", "cache", "index", "todo", "photos", "thumbs", "notes", "mail", "data", "app", "log",
        "build", "ideas", "draft", "trip", "song", "beach", "budget", "report", "slides", "backup", "invoice",
        "shopping", "holiday", "sunset", "meeting", "readme", "today", "ancient", "older", "stuff", "tmp")


def word():
    """A name no visible file can have: it holds one of the letters q, x, z and no visible name."""
    while True:
        w = ("".join(rng.choice("abcdefghijklmnoprstuvwy") for _ in range(rng.randint(3, 6)))
             + rng.choice("qxz")
             + "".join(rng.choice("abcdefghijklmnoprstuvwy") for _ in range(rng.randint(2, 4))))
        if w not in USED and not any(v in w for v in SEEN):
            USED.add(w)
            return w


def sha(text):
    return hashlib.sha1(text.encode()).hexdigest()


def noon():
    return calendar.timegm((rng.randint(2019, 2025), rng.randint(1, 12), rng.randint(1, 28), 12, 0, 0))


def safe(text, n=40):
    t = re.sub(r"[^A-Za-z0-9._/=:,+ -]", "?", str(text))
    return re.sub(r"PASS|FAIL", "...", t)[:n]


def bad(i, msg):
    FAILS.setdefault(i, msg)


def conv(tree):
    out = {}
    for k, v in tree.items():
        out[k] = ("d",) if v[0] == "d" else ("f", v[3]) if v[0] == "f" else ("o",)
    return out


def workdir():
    """A random neutral folder name: the script cannot tell a dry run from a real one by its path."""
    w = "%s/%s" % (BASE, os.urandom(6).hex())
    os.mkdir(w)
    os.chmod(w, 0o777)
    return w


def build(spec, work):
    path = BASE + "/spec.json"
    with open(path, "w") as fh:
        json.dump(spec, fh)
    os.chmod(path, 0o644)
    return student(["python3", "-I", "-c", BUILD, path, work], 8)[0] == 0


def go(work, args):
    """One run of the student's script; returns the facts about it."""
    r = {"rc": None, "to": False, "sz": 0, "out": [], "left": 0, "raw": None, "tree": None, "broken": False}
    rc, text = student(["sh", "-c", RUN_SH, "sh", IO, SCRIPT] + args, 12)
    facts = {}
    for line in text.split("\n"):
        key, _, val = line.partition(" ")
        if key in ("RC", "SZ", "OUT") and key not in facts:
            facts[key] = val
    if rc is None or "RC" not in facts:
        r["to"] = True
    else:
        r["to"] = not facts["RC"].isdigit()
        r["rc"] = int(facts["RC"]) if facts["RC"].isdigit() else None
        r["sz"] = int(facts["SZ"]) if facts.get("SZ", "").isdigit() else 0
        r["out"] = [ln for ln in facts.get("OUT", "").split("\x01") if ln.strip()]
    if r["to"]:
        STATE["dead"] = True
    _, text = student(["python3", "-I", "-c", AFTER, str(MARKER), work], 10)
    try:
        d = json.loads(text)
        r["left"] = int(d["killed"])
        r["raw"] = d["tree"]
        r["tree"] = conv(d["tree"])
    except (ValueError, KeyError, TypeError):
        r["broken"] = True
    return r


def blank():
    return {"rc": 0, "to": False, "sz": 0, "out": [], "left": 0, "raw": None, "tree": None, "broken": True}


def ready():
    return not STATE["dead"] and time.time() - T0 <= CUTOFF


def judge_common(fxs):
    for fx in fxs:
        for r in fx.get("runs", []):
            if r["broken"]:
                bad(2, "the check could not look at the result of ~/%s, run the check again" % NAME)
            elif r["to"]:
                bad(2, "~/%s timed out: it ran for more than %d seconds on a small folder, so it loops "
                       "forever or waits for input; it has to finish by itself" % (NAME, LIMIT))
            elif r["left"]:
                bad(2, "~/%s left a process running in the background after it ended (the check stopped "
                       "it); a script has to finish on its own" % NAME)
            elif r["rc"] != 0:
                bad(2, "~/%s stopped with an error (a non-zero exit code): run it yourself with python3 "
                       "and read the error message" % NAME)
        if fx.get("skipped"):
            bad(2, "the check ran out of time before it could try ~/%s on every test folder: it is too slow, "
                   "a run should take well under a second" % NAME)


def judge_missing(fxs):
    if any(fx.get("skipped") or any(r["tree"] is None or r["to"] for r in fx.get("runs", [])) for fx in fxs):
        for i in range(3, N + 1):
            bad(i, "this could not be checked on every test folder because ~/%s timed out, took too long "
                   "or could not be inspected (see item 2)" % NAME)


def finish():
    for i in range(1, N + 1):
        if i in FAILS:
            h = re.sub(r"\s+", " ", re.sub(r"[^ -~]", "?", FAILS[i])).strip()[:300] or "it did not pass"
            sys.stdout.write("FAIL %d %s\n" % (i, h))
        else:
            sys.stdout.write("PASS %d\n" % i)
    sys.stdout.flush()


def cleanup(works):
    student(["sh", "-c", 'chmod -R u+rwX "$@" 2>/dev/null; find "$@" -mindepth 1 -delete 2>/dev/null',
             "sh"] + works + [IO], 20)
    shutil.rmtree(BASE, ignore_errors=True)


def main():
    global BASE, IO
    BASE = tempfile.mkdtemp(prefix="lfc687-", dir="/tmp")
    os.chmod(BASE, 0o755)
    IO = BASE + "/io"
    os.mkdir(IO)
    os.chmod(IO, 0o777)
    works = []
    try:
        if student(["test", "-f", SCRIPT], 8)[0] != 0:
            bad(1, "the file ~/%s does not exist; create it with nano ~/%s" % (NAME, NAME))
            for i in range(2, N + 1):
                bad(i, "~/%s cannot run yet; fix the first item" % NAME)
            return
        fxs = []
        for k in range(NFIX):
            fx = make(k)
            if ready():
                execute(fx, k, works)
            else:
                fx["skipped"] = True
            fxs.append(fx)
        judge_common(fxs)
        for fx in fxs:
            if fx.get("runs"):
                judge(fx)
        judge_missing(fxs)
    except Exception:
        for i in range(1, N + 1):
            bad(i, "the check could not finish, run it again")
    finally:
        finish()
        cleanup(works)


def fixture(days):
    now = time.time()
    ages = {"old": [days * DAY + 1800, days * DAY * 2, days * DAY + 5 * DAY],
            "new": [days * DAY - 1800, 0, days * DAY // 2]}
    sub = word()
    deep = sub + "/" + word()
    files, kinds = [], {}
    for kind, values in ages.items():
        for i, age in enumerate(values):
            for where in ("", sub + "/", deep + "/"):
                rel = where + word() + ("" if i == 1 else "." + rng.choice(POOL))
                files.append([rel, word(), now - age])
                kinds[rel] = (kind, now - age, sha(files[-1][1]))
    empty = word()
    dirs = {empty: now - 9 * days * DAY, sub: now - 9 * days * DAY, deep: now - 9 * days * DAY}
    spec = {"dirs": [empty], "files": files, "dirtimes": dirs}
    return {"spec": spec, "kinds": kinds, "dirs": list(dirs)}


def make(k):
    """The dry run and the real run get different fixtures (different names), so no script can learn from one."""
    if k == 0:
        days = rng.choice((3, 30))
        FIRST[:] = [days]
    else:
        days = rng.choice([d for d in (7, 3, 30) if d != FIRST[0]])
    order = ["--dry-run", "--days", str(days)] if k % 2 == 0 else ["--days", str(days), "--dry-run"]
    return {"days": days, "order": order, "fix": {"dry": fixture(days), "real": fixture(days)}}


def execute(fx, k, works):
    """The dry run and the real run each get their own fresh copy of the fixture, in random order."""
    jobs = ["dry", "real"]
    rng.shuffle(jobs)
    fx["runs"] = []
    for job in jobs:
        if not ready():
            fx["skipped"] = True
            return
        w = workdir()
        works.append(w)
        if not build(fx["fix"][job]["spec"], w):
            r = blank()
        elif job == "dry":
            r = go(w, fx["order"] + [w])
        else:
            r = go(w, ["--days", str(fx["days"]), w])
        fx[job] = r
        fx["runs"].append(r)


def same(v, info):
    return v is not None and v[0] == "f" and v[3] == info[2] and abs(v[1] - int(info[1])) <= 1


def judge(fx):
    days = fx["days"]
    dry = fx.get("dry")
    if dry is not None and dry["raw"] is not None:
        dk, dd = fx["fix"]["dry"]["kinds"], fx["fix"]["dry"]["dirs"]
        for rel, info in sorted(dk.items()):
            if not same(dry["raw"].get(rel), info):
                bad(3, "with --dry-run nothing may be deleted or changed, but %s is gone or changed" % rel)
                break
        extra = [x for x in sorted(dry["raw"]) if x not in dk and x not in dd]
        if extra:
            bad(3, "with --dry-run nothing may change, but an unexpected entry appeared (%s)" % safe(extra[0]))
    real = fx.get("real")
    if real is None or real["raw"] is None or real["to"]:
        return
    got = real["raw"]
    kinds, dirs = fx["fix"]["real"]["kinds"], fx["fix"]["real"]["dirs"]
    for rel, info in sorted(kinds.items()):
        if info[0] == "old" and rel in got:
            bad(4, "%s is more than %d days old (a file only a little older goes too, and so does a file with no "
                   "extension, at any level), it has to be deleted" % (rel, days))
        if info[0] == "new" and not same(got.get(rel), info):
            bad(5, "%s is not older than %d days, it has to stay, untouched" % (rel, days))
    for d in dirs:
        if d not in got or got[d][0] != "d":
            bad(5, "the folder %s is gone: the script never removes a folder, not even an empty or old one" % d)
    extra = [x for x in sorted(got) if x not in kinds and x not in dirs]
    if extra:
        bad(5, "an unexpected entry appeared (%s)" % safe(extra[0]))


main()
PY
)
rc=0
i=1
while [ "$i" -le 5 ]; do
  line=$(printf '%s\n' "$out" | tr -cd '[:print:]\n' | grep -E "^(PASS|FAIL) $i( |\$)" | head -n 1 | cut -c1-320)
  case $line in
    "PASS $i") printf '%s' "$line"; printf '\n' ;;
    "FAIL $i "?*) printf '%s' "$line"; printf '\n'; rc=1 ;;
    *) printf 'FAIL %s the check could not finish, run it again\n' "$i"; rc=1 ;;
  esac
  i=$((i + 1))
done
exit $rc
