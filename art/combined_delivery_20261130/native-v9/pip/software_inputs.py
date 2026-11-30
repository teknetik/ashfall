"""Physical X11 input for a slow software renderer. Use only observed player locations."""
from contextlib import suppress
import json
import math
import time


def install_inputs(qa, after_warmup):
    base_tap = qa.tap
    base_hold = qa.hold
    real_wait = qa.wait
    real_command = qa.cmd
    warmed = set()

    def frame():
        return qa.snap()["frame"]

    def wait_for_frame(previous, wall_timeout=25):
        real_wait(lambda: frame() > previous, wall_timeout, step=.03, what="a new rendered input frame")

    def command(action, timeout=10, settle=.12, **kwargs):
        if qa.RUN not in warmed and qa.state() == "Play":
            first = frame()
            real_wait(lambda: frame() >= first + 5, 110, what="five frames after actual Continue")
            warmed.add(qa.RUN)
            after_warmup()
        cold = action in ("view", "goto", "time", "cameraYaw", "cameraPitch", "cameraBoom")
        readonly = action in ("vehicleState", "populationSnapshot", "settingsSnapshot", "uiSnapshot")
        before = None
        with suppress(Exception):
            before = frame()
        began = time.monotonic()
        try:
            result = real_command(action, max(timeout, 110 if (cold or readonly) else 25), settle, **kwargs)
            if action in ("goto", "view", "time"):
                acknowledged = frame()
                real_wait(lambda: frame() >= acknowledged + 2, 110, step=.05, what="two frames rendered after "+action)
            return result
        finally:
            # Secondary telemetry must preserve the command's original exception.
            with suppress(Exception):
                with (qa.RUN / "command-observation.jsonl").open("a") as log:
                    log.write(json.dumps(dict(action=action, frameBefore=before, frameAfter=frame(),
                                              wallSeconds=time.monotonic()-began)) + "\n")

    def tap(name, secs=.08, settle=.22):
        if qa.state() == "MainMenu":
            return base_tap(name, secs, settle)
        qa.focus()
        before = frame()
        qa.key(name, True)
        try:
            wait_for_frame(before)
        finally:
            qa.key(name, False)
        # A modal or an animation is observed separately by the suite's real assertions.

    def hold(names, secs):
        if qa.state() == "MainMenu":
            return base_hold(names, secs)
        keys = [names] if isinstance(names, str) else names
        qa.focus()
        before = frame()
        began = time.monotonic()
        for key in keys:
            qa.key(key, True)
        try:
            real_wait(lambda: frame() > before and time.monotonic()-began >= secs,
                      max(25,secs+15), step=.03, what="held input read in an engine frame")
        finally:
            for key in reversed(keys):
                qa.key(key, False)

    def walk_original(x, z, tol=.8, timeout=25, run=False):
        # Meet the tighter original fine-approach tolerances before its own
        # independent check. The only position-changing input here is real W.
        tolerance = (.13 if .35 <= tol <= .36 else tol)
        deadline = time.monotonic() + max(65, min(180, timeout*4))
        stride = None
        side = 1
        while time.monotonic() < deadline:
            before = qa.pos()
            dx, dz = x-before[0], z-before[2]
            distance = math.hypot(dx,dz)
            if distance <= tolerance:
                return distance
            yaw = math.atan2(dx,dz)
            if stride and distance < stride - tolerance:
                # Two equal-length footsteps can reach a closer point by turning
                # between them. An oblique first stride leaves the target one stride away.
                yaw += side * math.acos(min(1, distance/(2*stride)))
                side *= -1
            qa.yaw(math.degrees(yaw))
            qa.focus()
            previous = frame()
            first_motion_frame = previous
            qa.key("w", True)
            try:
                while time.monotonic() < deadline:
                    wait_for_frame(previous)
                    previous = frame()
                    p = qa.pos()
                    travelled = qa.dist_xz(before,p)
                    if travelled > .025 and (distance < 3 or qa.dist_xz(p,[x,0,z]) <= 2.5):
                        break
                    if travelled > distance+1 or travelled < .025 and previous > first_motion_frame+5:
                        break
            finally:
                qa.key("w", False)
            off_frame = frame()
            real_wait(lambda: frame()>off_frame and qa.snap()["player"]["speed"]<=.05,
                      25, step=.03, what="released W and stationary feet")
            moved = qa.dist_xz(before, qa.pos())
            if distance < 3 and moved>.08:
                stride=moved
        raise TimeoutError(f"Real-input approach stalled at {qa.pos()}, target {(x,z)}, tolerance {tolerance}")

    def walk_to(x, z, tol=.8, timeout=25, run=False):
        if tol >= .4:
            return walk_original(x, z, tol, timeout, run)
        camera = qa.snap()['camera']
        saved_pitch, saved_boom = camera['pitch'], camera['boom']
        before = frame()
        began = time.monotonic()
        try:
            # Looking at nearby paving reduces the software renderer's visible work.
            # Original physical movement, landing and contact predicates remain in force.
            command('cameraBoom', boom=0.)
            command('cameraPitch', pitch=80.)
            first = frame()
            real_wait(lambda: frame() >= first+3, 110, what='three downward-view frames before precise walking')
            return walk_original(x, z, tol, timeout, run)
        finally:
            qa.release_all()
            with suppress(Exception):
                with (qa.RUN/'foot-camera-observations.jsonl').open('a') as stream:
                    stream.write(json.dumps(dict(target=[x,z],tolerance=tol,frameBefore=before,frameAfter=frame(),wallSeconds=time.monotonic()-began,position=qa.pos()))+'\n')
            command('cameraPitch', pitch=saved_pitch)
            command('cameraBoom', boom=saved_boom)

    qa.wait = lambda predicate, timeout=10, step=.1, what="condition": real_wait(predicate,
              min(210,max(timeout,4*timeout)) if timeout<60 else timeout, step, what)
    qa.cmd, qa.tap, qa.hold, qa.walk_to = command, tap, hold, walk_to
