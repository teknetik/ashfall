"""Run one explicitly scheduled CPU-native job inside its existing systemd scope."""
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BASE = Path.home() / ".local/state/ward-programme"
ROOT = Path("/home/teknetik/code/ao2")
scope = os.environ["RH_UNIT"]
out = Path(os.environ["ATHEN_OUT"])
out.mkdir(exist_ok=False, parents=True)

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def foreign_app():
    for p in Path("/proc").glob("[0-9]*"):
        try:
            exe = (p / "exe").resolve(strict=True)
            if str(exe).endswith(("/Editor/Unity", "/blender", "/AthenHill.x86_64")) and scope not in (p / "cgroup").read_text():
                return f"{p.name} {exe}"
        except (OSError, RuntimeError):
            continue
    return None

def free_kib():
    return int(Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0])

def guard():
    grant = json.loads((HERE / "grant.json").read_text())
    if grant["status"] != "READY" or grant["bootId"] != Path("/proc/sys/kernel/random/boot_id").read_text().strip():
        raise RuntimeError("No matching CPU-native reservation")
    t = time.time()
    if not grant["startEpoch"] <= t < grant["endEpoch"] - 7:
        raise RuntimeError("Outside CPU-native reservation")
    if Path(os.environ["ATHEN_EXE"]).resolve() != Path(grant["exe"]).resolve():
        raise RuntimeError("Unexpected player path")
    if (other := foreign_app()):
        raise RuntimeError("User or foreign app running: " + other)
    return grant

def log_metrics(group, stream):
    data = {"utc": now(), "systemAvailableKiB": free_kib()}
    for name in ("memory.current", "memory.peak", "memory.swap.current", "memory.swap.peak", "memory.events"):
        f = group / name
        if f.exists():
            data[name] = f.read_text().strip()
    stream.write(json.dumps(data) + "\n")
    stream.flush()

grp = Path("/sys/fs/cgroup") / Path("/proc/self/cgroup").read_text().strip().split("::",1)[1].lstrip("/")
if grp.name != scope:
    raise RuntimeError(f"Wrong cgroup {grp}")
locks = [(BASE / name).open("a") for name in ("blender-1.lock", "unity.lock")]
for f in locks:
    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
subprocess.run(["systemctl","--user","is-active","--quiet","ward-watchdog.service"], check=True)
grant = guard()
if free_kib() < grant["startRamGiB"] * 1024**2:
    raise RuntimeError(f"Insufficient available RAM for CPU renderer: {free_kib()} KiB")
for rel,expected in json.loads((HERE/"scripts-sha256.json").read_text()).items():
    if hashlib.sha256((HERE/rel).read_bytes()).hexdigest()!=expected:raise RuntimeError("Native wrapper changed: "+rel)
script = Path(os.environ["ATHEN_TEST_SCRIPT"]).resolve()
if hashlib.sha256(script.read_bytes()).hexdigest()!=grant["testScriptSha256"]:raise RuntimeError("Resident test changed since grant")
if str(script) not in grant["scripts"]:
    raise RuntimeError(f"Script outside CPU-native reservation: {script}")
identity = Path(grant["exe"]).resolve().parent / "BUILD-IDENTITY.json"
if not identity.is_file() or identity.read_bytes() != (HERE / "candidate-identity.json").read_bytes():
    raise RuntimeError("Candidate identity changed since grant")
(out/"inherited-build-label.json").write_bytes(identity.read_bytes())
fingerprints={}
for filename, expected in grant["fingerprints"].items():
    with (identity.parent/filename).open("rb") as stream:
        actual=hashlib.file_digest(stream,"sha256").hexdigest()
    if actual != expected:
        raise RuntimeError(f"Wrong candidate file {filename}: {actual}")
    fingerprints[filename]=actual
(out/"observed-candidate.json").write_text(json.dumps({"scope":grant["purpose"],"binaryFiles":fingerprints},indent=2)+"\n")
(out/"resource-grant.json").write_text(json.dumps(grant,indent=2)+"\n")
for filename,expected in grant.get('extraFiles',{}).items():
    with Path(filename).open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=expected:
            raise RuntimeError('Bound workshop receipt or settings changed: '+filename)
for key,value in grant.get('environment',{}).items():
    if key not in ('MULE_WORKSHOP_CASE','MULE_WORKSHOP_BINDING','MULE_WORKSHOP_EARNED'):
        raise RuntimeError('Unexpected native environment key: '+key)
    os.environ[key]=str(value)
child = subprocess.Popen([str(HERE/"run.sh")], cwd=ROOT)
rc = None
try:
    with (out/"memory.jsonl").open("w") as metrics:
        while child.poll() is None:
            log_metrics(grp, metrics)
            guard()
            time.sleep(2)
        log_metrics(grp, metrics)
        rc = child.returncode
finally:
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
    (out/"job-exit.json").write_text(json.dumps({"finished": now(), "scope": scope, "childExit": rc})+"\n")
logs=list(out.rglob("Player.log"))
issues=[]
for log in logs:
    for number,line in enumerate(log.read_text(errors="replace").splitlines(),1):
        if re.search(r"(?:NullReferenceException|IndexOutOfRangeException|MissingReferenceException|InvalidOperationException|Assertion failed|AssertionException|Fatal error|SIGSEGV)",line):
            issues.append(dict(path=str(log),line=number,text=line[:1000]))
(out/"runtime-log-review.json").write_text(json.dumps(dict(logs=[str(p) for p in logs],issues=issues),indent=2)+"\n")
if rc==0 and (not logs or issues):rc=1
(out/"qualification-exit.json").write_text(json.dumps(dict(exitCode=rc,logs=len(logs),runtimeIssues=len(issues)))+"\n")
sys.exit(rc)
