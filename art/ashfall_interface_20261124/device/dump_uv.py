"""QA helper: draw the UV layouts of AnchorMetal and AnchorWebbing (LOD0) to work/uv_<name>.png.
Visible faces light grey, hidden faces dark red, palm-facing faces blue. Run: blender.sh /abs/path/dump_uv.py"""
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "anchor_device.blend"))
S = 1024
for name in ("AnchorMetal", "AnchorWebbing"):
    ob = bpy.data.objects[name]
    me = ob.data
    uv = me.uv_layers["UVMap"]
    hid = me.attributes.get("hidden")
    img = np.zeros((S, S, 3), np.float32)
    for p in me.polygons:
        pts = [uv.data[li].uv[:] for li in p.loop_indices]
        h = hid.data[p.index].value if hid else 0
        col = (0.45, 0.08, 0.08) if h else ((0.2, 0.35, 0.9) if p.normal.z < -0.35 else (0.85, 0.85, 0.8))
        for i in range(1, len(pts) - 1):
            tri = np.array([pts[0], pts[i], pts[i + 1]]) * S
            x0, y0 = np.floor(tri.min(0)).astype(int)
            x1, y1 = np.ceil(tri.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, S - 1), min(y1, S - 1)
            if x1 < x0 or y1 < y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = tri
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-12:
                continue
            l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
            l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
            m = (l1 >= 0) & (l2 >= 0) & (1 - l1 - l2 >= 0)
            sub = img[y0:y1 + 1, x0:x1 + 1]
            sub[m] = col
    out = bpy.data.images.new("uv_" + name, S, S, alpha=False)
    rgba = np.concatenate([img, np.ones((S, S, 1), np.float32)], 2)
    out.pixels.foreach_set(rgba.ravel())
    out.filepath_raw = os.path.join(HERE, "work", "uv_%s.png" % name)
    out.file_format = "PNG"
    out.save()
    print("saved", out.filepath_raw)
print("RESULT ok")
