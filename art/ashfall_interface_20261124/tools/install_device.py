#!/usr/bin/env python3
"""Installs the Blender-made Anchor wrist device into the game (24 Nov 2026, Ashfall interface programme).

Copies art/ashfall_interface_20261124/device/AnchorDevice_LOD0.glb to
unity/AthenHill/Assets/AthenHill/Resources/Anchor/AnchorDevice.glb (the folder is created when missing) and does nothing
else. Unity imports it through glTFast at the next import and writes the .meta itself; the .meta (and so the GUID and
the import settings) survives later runs, because only the .glb is replaced.

Re-runnable: run it again whenever the device files are revised (same names). It copies only when the source differs
from the installed file, and prints what it did.

  python3 art/ashfall_interface_20261124/tools/install_device.py

The game finds the device by its Resources path (LatticeWristVisuals: Resources/Anchor/AnchorDevice); the old
Resources/Lattice/WristProcessor stays as the fallback when this file is missing. The mount transform is in code
(AnchorTuning.deviceMountPosition / deviceMountEuler), copied from device/attach.json ("attach.LeftForeArm.unity").
"""
import filecmp
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'art/ashfall_interface_20261124/device/AnchorDevice_LOD0.glb'
TARGET = ROOT / 'unity/AthenHill/Assets/AthenHill/Resources/Anchor/AnchorDevice.glb'


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()[:16]


def main():
    if not SOURCE.is_file():
        print('source missing: %s' % SOURCE)
        return 1
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if TARGET.is_file() and filecmp.cmp(SOURCE, TARGET, shallow=False):
        print('up to date: %s (%d bytes, sha256 %s)' % (TARGET.relative_to(ROOT), TARGET.stat().st_size, digest(TARGET)))
        return 0
    tmp = TARGET.with_name('.' + TARGET.name + '.tmp')  # dot-prefixed: Unity ignores it while it is being written
    shutil.copyfile(SOURCE, tmp)
    tmp.replace(TARGET)
    print('installed: %s -> %s (%d bytes, sha256 %s)' % (SOURCE.relative_to(ROOT), TARGET.relative_to(ROOT),
                                                         TARGET.stat().st_size, digest(TARGET)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
