"""Run context: logging to the run directory and Unreal's log, per-step JSON reports, error counting.

Engine-free (uses unreal.log when it is importable).
"""
import datetime
import json
import os
import sys
import time
import traceback
from pathlib import Path

try:  # inside the editor
    import unreal as _unreal
except ImportError:  # plain python3
    _unreal = None


def _default_run_dir():
    from . import paths
    state = paths.STATE
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    return state / "runs" / ("adhoc-" + stamp)


class RunContext:
    def __init__(self, run_dir=None, tag="adhoc"):
        self.run_dir = Path(run_dir) if run_dir else _default_run_dir()
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.tag = tag
        self.log_path = self.run_dir / "importer.log"
        self._log = self.log_path.open("a", encoding="utf-8")
        self.errors = []
        self.warnings = []
        self.step = None
        self.t0 = time.time()

    # --- logging -------------------------------------------------------------------------------------
    def _emit(self, level, msg):
        line = "%s [%s] %s%s" % (time.strftime("%H:%M:%S"), level, ("[%s] " % self.step) if self.step else "", msg)
        self._log.write(line + "\n")
        self._log.flush()
        if _unreal is not None:
            {"ERROR": _unreal.log_error, "WARN": _unreal.log_warning}.get(level, _unreal.log)("[ashfall] " + line)
        else:
            print(line, file=sys.stderr if level == "ERROR" else sys.stdout)

    def info(self, msg):
        self._emit("INFO", msg)

    def warn(self, msg):
        self.warnings.append({"step": self.step, "msg": msg})
        self._emit("WARN", msg)

    def error(self, msg, exc=None):
        if exc is not None:
            msg = "%s: %s\n%s" % (msg, exc, traceback.format_exc())
        self.errors.append({"step": self.step, "msg": msg})
        self._emit("ERROR", msg)

    # --- reports -------------------------------------------------------------------------------------
    def write_json(self, name, data):
        p = self.run_dir / name
        tmp = p.with_suffix(p.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True, default=_jsonable)
            f.write("\n")
        tmp.replace(p)
        return p

    def step_errors(self, step):
        return [e for e in self.errors if e["step"] == step]

    def close(self, summary):
        summary = dict(summary)
        summary.update(tag=self.tag, seconds=round(time.time() - self.t0, 1),
                       errors=len(self.errors), warnings=len(self.warnings))
        self.write_json("result.json", summary)
        self.write_json("errors.json", {"errors": self.errors, "warnings": self.warnings})
        self._log.close()


def _jsonable(o):
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    if isinstance(o, Path):
        return str(o)
    if isinstance(o, tuple):
        return list(o)
    return repr(o)
