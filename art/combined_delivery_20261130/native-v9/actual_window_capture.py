"""Capture only the active test player's own private X11 window."""
import hashlib
from pathlib import Path

def capture_window(qa, target):
    from Xlib import X
    from PIL import Image
    win = qa.window()
    display = qa._display()
    prop = win.get_full_property(display.intern_atom("_NET_WM_PID"), X.AnyPropertyType)
    if prop is None or int(prop.value[0]) != qa.pid():
        raise RuntimeError("Capture requires the test player's own mapped X11 window")
    geometry = win.get_geometry()
    if (geometry.width, geometry.height, geometry.depth) != (640, 360, 24):
        raise RuntimeError("Unexpected dimensions or depth for the software test window")
    data = win.get_image(0, 0, geometry.width, geometry.height, X.ZPixmap, 0xffffffff)
    if data is None or len(data.data) != geometry.width * geometry.height * 4:
        raise RuntimeError("Private X11 buffer did not contain a complete frame")
    raw = Image.frombytes("RGB", (geometry.width, geometry.height), data.data, "raw", "BGRX")
    if max(hi-lo for lo,hi in raw.getextrema()) < 20:
        raise RuntimeError("Player window is blank")
    target = Path(target)
    raw.save(target)
    return {"file":str(target), "sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
            "width":geometry.width, "height":geometry.height, "source":"Test player's X11 window pixels"}
