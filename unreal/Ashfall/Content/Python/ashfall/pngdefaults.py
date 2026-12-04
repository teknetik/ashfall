"""Tiny solid-colour PNGs for the masters' default texture parameters. Engine-free (zlib + struct only).

Generated instead of relying on engine textures so each default has the compression the sampler type needs
(sRGB colour, linear masks, flat normal), which an engine-provided texture cannot guarantee.
"""
import struct
import zlib
from pathlib import Path

from . import units

DEFAULTS = {
    # name: (rgba, settings as in scene.texture_settings)
    "T_Default_White": (units.DEFAULT_WHITE_RGBA, {"srgb": True, "compression": "default", "flip_green": False}),
    "T_Default_White_Linear": (units.DEFAULT_WHITE_RGBA, {"srgb": False, "compression": "masks", "flip_green": False}),
    "T_Default_Black": (units.DEFAULT_BLACK_RGBA, {"srgb": True, "compression": "default", "flip_green": False}),
    "T_Default_Normal": (units.DEFAULT_FLAT_NORMAL_RGBA, {"srgb": False, "compression": "normal", "flip_green": False}),
    # look pass (1 Dec 2026): defaults for the look masters' extra data slots
    "T_Default_Black_Linear": (units.DEFAULT_BLACK_RGBA, {"srgb": False, "compression": "masks", "flip_green": False}),
    "T_Default_Grey_Linear": ((128, 128, 128, 255), {"srgb": False, "compression": "masks", "flip_green": False}),
}

# Which default each master texture parameter starts from.
PARAM_DEFAULT = {"BaseColorTex": "T_Default_White", "EmissiveTex": "T_Default_White",
                 "NormalTex": "T_Default_Normal", "MetallicTex": "T_Default_White_Linear",
                 "RoughnessTex": "T_Default_White_Linear", "OcclusionTex": "T_Default_White_Linear"}


def png_bytes(rgba, size=units.DEFAULT_TEXTURE_SIZE):
    raw = b"".join(b"\x00" + bytes(rgba) * size for _ in range(size))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def write_defaults(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, (rgba, settings) in DEFAULTS.items():
        p = folder / (name + ".png")
        data = png_bytes(rgba)
        if not p.exists() or p.read_bytes() != data:
            p.write_bytes(data)
        out[name] = (p, settings)
    return out
