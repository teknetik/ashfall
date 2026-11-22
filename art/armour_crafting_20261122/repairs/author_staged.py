"""Builds the walk-in Repairs into repairs/staged/, never into Assets.

  ~/.local/state/ward-programme/blender.sh art/armour_crafting_20261122/repairs/author_staged.py

Runs the real north avenue author (art/north_avenue_20260930/author_north_shops.py repairs) with three changes made
in memory: the front shutter rolled up, the room added, the output folder. The exterior's random layout is the same
because the room is built last, as it is for Salvage. Nothing in the shared authors is edited.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'north_avenue_20260930'))
import author_north_shops as north  # noqa: E402
import repairs_interior as room  # noqa: E402


class WalkInShop(north.NShop):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        room.prepare(self)

    def shutter(self, face, *a, **k):
        if face == 'front':
            k['open'] = True
        return super().shutter(face, *a, **k)


_repairs = north.repairs


def repairs(lod):
    closed = north.NShop
    north.NShop = WalkInShop
    try:
        s = _repairs(lod)
    finally:
        north.NShop = closed
    room.add(s)
    return s


out = HERE / 'staged'
out.mkdir(exist_ok=True)
north.OUT = out
north.HERE = out                    # main() saves its .blend beside HERE
north.SHOPS = {'repairs': repairs}
sys.argv = [sys.argv[0], '--', 'repairs']
north.main()
