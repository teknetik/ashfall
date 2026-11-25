"""The first-person (Centred) conversation backdrop at 1:1 (VERIFY-1, conversation item 4): Vex at the gate in first
person, exactly as the native capture of 22 Nov frames him (conversation-vex-first-person.png, Dialogue, focus on
choice0). The capture carries the old interface: the centred dialogue window over his chest and the edge panels. Their
rectangles come from the capture's own layout file (conversation-vex-first-person-layout.json: identity, compass,
objective-box + top-actions, modal, chat, hotbar, key-hints; each grown by 8 px for its outline and glow) and are filled
by a push-pull smoothing of the pixels round them, so no invented detail is drawn: the filled areas read as soft
smudges of the surrounding paving and cloth. The capture has no shade (`shade` has no background in that layout file),
so the rest of the frame is the game's own pixels. Writes work/bg-vex-fp-1to1.png and adds its record to
work/backdrops.json.
Usage: python3 -I prep_firstperson.py
"""
import json
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
WORK = HERE / "work"
SRC = Path("/home/teknetik/code/ao2/unity/evidence/npc_rebuild/20261122/camera/run/conversation-vex-first-person.png")
LAYOUT = SRC.with_name("conversation-vex-first-person-layout.json")
DST = WORK / "bg-vex-fp-1to1.png"
NAMES = ["identity", "compass", "objective-box", "top-actions", "modal", "chat", "hotbar", "key-hints"]
GROW = 8
EXTRA = [[1780, 1046, 140, 34]]   # the "Development Build" watermark (not an element of the HUD document)


def read(path):
    ppm = subprocess.run(["magick", str(path), "-depth", "8", "ppm:-"], capture_output=True, check=True).stdout
    parts = ppm.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return np.frombuffer(parts[3], dtype=np.uint8).reshape(h, w, 3).astype(float)


def write(img, path):
    h, w, _ = img.shape
    data = b"P6\n%d %d\n255\n" % (w, h) + np.clip(np.rint(img), 0, 255).astype(np.uint8).tobytes()
    subprocess.run(["magick", "ppm:-", "-depth", "8", str(path)], input=data, check=True)


def down(c, w):
    h, wd = w.shape
    if h % 2:
        c = np.concatenate([c, c[-1:]], 0); w = np.concatenate([w, w[-1:]], 0)
    if wd % 2:
        c = np.concatenate([c, c[:, -1:]], 1); w = np.concatenate([w, w[:, -1:]], 1)
    h2, w2 = w.shape[0] // 2, w.shape[1] // 2
    cs = c.reshape(h2, 2, w2, 2, 3).sum((1, 3))
    ws = w.reshape(h2, 2, w2, 2).sum((1, 3))
    return cs, ws


def up(col, shape):
    """Nearest upsample by 2, then a 3 x 3 box blur, cropped to shape."""
    u = np.repeat(np.repeat(col, 2, 0), 2, 1)[:shape[0], :shape[1]]
    p = np.pad(u, ((1, 1), (1, 1), (0, 0)), mode="edge")
    return sum(p[dy:dy + shape[0], dx:dx + shape[1]] for dy in range(3) for dx in range(3)) / 9.0


def pushpull(img, valid):
    """Fill the pixels where valid is 0 from their surroundings (Gortler-style push-pull)."""
    cols, ws = [], []
    c, w = img * valid[..., None], valid.astype(float)
    while True:
        col = np.where(w[..., None] > 0, c / np.maximum(w, 1e-9)[..., None], 0)
        cols.append(col); ws.append(np.clip(w, 0, 1))
        if (w > 0).all() or min(w.shape) <= 2:
            break
        c, w = down(c, w)
    out = cols[-1]
    for k in range(len(cols) - 2, -1, -1):
        u = up(out, cols[k].shape[:2])
        a = ws[k][..., None]
        out = cols[k] * a + u * (1 - a)
    return out


img = read(SRC)
layout = json.loads(LAYOUT.read_text(encoding="utf-8"))
rects = []
for e in layout["elements"]:
    if e.get("name") in NAMES and e.get("visible"):
        x, y, w, h = e["bounds"]
        rects.append([int(x) - GROW, int(y) - GROW, int(w) + 2 * GROW, int(h) + 2 * GROW])
rects += EXTRA
valid = np.ones(img.shape[:2])
for x, y, w, h in rects:
    valid[max(0, y):y + h, max(0, x):x + w] = 0
filled = pushpull(img, valid)
out = img * valid[..., None] + filled * (1 - valid[..., None])
write(out, DST)

rec = json.loads((WORK / "backdrops.json").read_text(encoding="utf-8"))
rec["bg-vex-fp-1to1"] = {
    "source": str(SRC), "crop": [1920, 1080, 0, 0], "scale": 1.0,
    "what": "Vex at the gate, first person (Centred), 1:1; the old interface's rectangles (from the capture's layout file, "
            "grown 8 px) filled by push-pull smoothing of their surroundings; no shade in the capture",
    "filled_rects_xywh": rects,
}
(WORK / "backdrops.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
print("wrote", DST, "filled", len(rects), "rectangles")
