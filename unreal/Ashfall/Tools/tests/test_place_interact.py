"""Step `interact` (place_interact.plan) against the real export: one actor per world interaction, with the fields the
C++ actors read (owner: interact area, port/NOTES-interact.md)."""
import json
import sys
import types
import unittest
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parents[2] / "Content" / "Python"
sys.path.insert(0, str(PKG_DIR))
EXPORT = Path(__file__).resolve().parents[4] / "port" / "export" / "interact" / "interact.json"
STAGED = Path(__file__).resolve().parents[2] / "Content" / "Ashfall" / "Data" / "Json" / "Interact" / "interact.json"


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return type(name, (), {})


sys.modules.setdefault("unreal", _Stub("unreal"))
from ashfall import place_interact  # noqa: E402


class PlaceInteractTest(unittest.TestCase):
    def setUp(self):
        src = EXPORT if EXPORT.exists() else STAGED
        if not src.exists():
            self.skipTest("interact.json not exported")
        self.doc = json.loads(src.read_text(encoding="utf-8"))

    def test_one_actor_per_interaction(self):
        kinds = [k for k, _, _, _ in place_interact.plan(self.doc)]
        for k in ("jack", "terminal", "locker", "bunk", "door", "zone"):
            self.assertEqual(kinds.count(k), 1, k)

    def test_fields(self):
        rec = {k: (pose, props) for k, _, pose, props in place_interact.plan(self.doc)}
        self.assertAlmostEqual(rec["jack"][1]["range_metres"], 3.15, places=3)
        self.assertEqual(rec["terminal"][1]["terminal_id"], "berms_mid")
        self.assertEqual(rec["terminal"][1]["required_key_id"], "berms_relay_key")
        self.assertEqual(rec["locker"][1]["prompt"], "E · Open the locker")
        self.assertEqual(rec["bunk"][1]["prompt"], "E · Rest on the bunk")
        self.assertEqual(rec["door"][1]["prompt"], "E · Locked door")
        self.assertEqual(len(rec["zone"][1]["size_unity"]), 3)

    def test_actor_yaw_matches_unity_facing(self):
        # actor +X looks along the Unity object's +Z: Unity yaw 0 -> Unreal yaw 90, Unity yaw 90 -> 180
        self.assertAlmostEqual(place_interact.actor_yaw(0.0), 90.0, places=4)
        self.assertAlmostEqual(abs(place_interact.actor_yaw(90.0)), 180.0, places=4)


if __name__ == "__main__":
    unittest.main()
