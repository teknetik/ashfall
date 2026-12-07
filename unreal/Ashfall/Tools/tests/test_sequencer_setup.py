"""Unit tests for ashfall.sequencer_setup pure specs, math, and report generation."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import sequencer_setup as SS  # noqa: E402


class SequencerSetupTests(unittest.TestCase):
    def test_beat_specs_valid_and_complete(self):
        names = [s["name"] for s in SS.BEAT_SPECS]
        beats = [s["beat"] for s in SS.BEAT_SPECS]
        self.assertEqual(names, ["LS_WardenIntro", "LS_SpanCollapse", "LS_WardenRescue"])
        self.assertEqual(beats, ["WardenIntro", "SpanCollapse", "WardenRescue"])
        for spec in SS.BEAT_SPECS:
            self.assertEqual(SS.validate_beat_spec(spec), [], f"spec {spec['name']} failed validation")
            self.assertTrue(spec["package_path"].startswith("/Game/Ashfall/Cinematics/LS_"))

    def test_validate_beat_spec_rejects_bad_inputs(self):
        bad = dict(SS.BEAT_SPECS[0])
        bad["duration_seconds"] = 0.0
        bad["cam_end"] = bad["cam_start"]
        bad["package_path"] = "/Game/Other/Bad"
        problems = SS.validate_beat_spec(bad)
        self.assertGreaterEqual(len(problems), 3)

    def test_compute_look_rotation_axes(self):
        # Looking straight along +X -> pitch 0, yaw 0, roll 0
        self.assertEqual(SS.compute_look_rotation((0.0, 0.0, 0.0), (100.0, 0.0, 0.0)), (0.0, 0.0, 0.0))
        # Looking straight along +Y -> yaw +90
        self.assertEqual(SS.compute_look_rotation((0.0, 0.0, 0.0), (0.0, 100.0, 0.0)), (0.0, 90.0, 0.0))
        # Looking 45 deg up along +X,+Z -> pitch +45
        pitch, yaw, roll = SS.compute_look_rotation((0.0, 0.0, 0.0), (100.0, 0.0, 100.0))
        self.assertAlmostEqual(pitch, 45.0, places=2)
        self.assertAlmostEqual(yaw, 0.0, places=2)
        self.assertEqual(roll, 0.0)

    def test_build_keyframes_for_spec_frames_and_bounds(self):
        for spec in SS.BEAT_SPECS:
            kfs = SS.build_keyframes_for_spec(spec)
            self.assertEqual(len(kfs), 3)
            self.assertEqual(kfs[0]["frame"], 0)
            self.assertGreater(kfs[1]["frame"], 0)
            self.assertLess(kfs[1]["frame"], kfs[2]["frame"])
            self.assertEqual(kfs[2]["frame"], SS.total_frames_for_spec(spec))
            self.assertNotEqual(kfs[0]["location"], kfs[2]["location"])

    def test_build_report_structure(self):
        entries = [
            {"beat": "WardenIntro", "name": "LS_WardenIntro", "ok": True},
            {"beat": "SpanCollapse", "name": "LS_SpanCollapse", "ok": True},
            {"beat": "WardenRescue", "name": "LS_WardenRescue", "ok": False},
        ]
        report = SS.build_report(entries, audit_only=False, probes={"LevelSequence": True})
        self.assertEqual(report["folder"], "/Game/Ashfall/Cinematics")
        self.assertEqual(report["total_beats"], 3)
        self.assertEqual(report["ok_count"], 2)
        self.assertFalse(report["audit_only"])
        self.assertTrue(report["probes"]["LevelSequence"])

    def test_run_writes_report_with_mocked_unreal(self):
        class _DummyCtx:
            def __init__(self, run_dir):
                self.run_dir = Path(run_dir)
                self.errors = []
                self.warnings = []
                self.infos = []

            def info(self, msg):
                self.infos.append(msg)

            def warn(self, msg):
                self.warnings.append(msg)

            def error(self, msg, exc=None):
                self.errors.append(msg)

            def write_json(self, name, data):
                out = self.run_dir / name
                out.write_text(json.dumps(data, indent=2), encoding="utf-8")
                return out

        class _DummyObj:
            def __init__(self, name="Obj"):
                self._name = name
                self.channel_name = name

            def get_name(self):
                return self._name

        class _FakeUnreal:
            class FrameRate:
                def __init__(self, numerator=30, denominator=1):
                    self.numerator = numerator
                    self.denominator = denominator

            class FrameNumber:
                def __init__(self, value=0):
                    self.value = value

            class MovieSceneNumericChannelType:
                FLOAT = "FLOAT"
                DOUBLE = "DOUBLE"

            class LevelSequence:
                pass

            class LevelSequenceFactoryNew:
                pass

            class CineCameraActor:
                pass

            class MovieScene3DTransformTrack:
                pass

            class MovieSceneCameraCutTrack:
                pass

            class EditorAssetLibrary:
                @staticmethod
                def make_directory(_path):
                    return True

                @staticmethod
                def does_asset_exist(_path):
                    return False

                @staticmethod
                def save_loaded_asset(_asset, _only_if_dirty):
                    return True

            class AssetToolsHelpers:
                @staticmethod
                def get_asset_tools():
                    class _Tools:
                        @staticmethod
                        def create_asset(name, _folder, _cls, _factory):
                            return _DummyObj(name)

                    return _Tools()

            class MovieSceneSequenceExtensions:
                @staticmethod
                def get_tracks(_seq):
                    return []

                @staticmethod
                def get_bindings(_seq):
                    return []

                @staticmethod
                def set_display_rate(_seq, _rate):
                    pass

                @staticmethod
                def set_playback_range(_seq, _start, _end):
                    pass

                @staticmethod
                def set_view_range(_seq, _s, _e):
                    pass

                @staticmethod
                def set_work_range(_seq, _s, _e):
                    pass

                @staticmethod
                def add_spawnable_from_class(_seq, _cls):
                    return _DummyObj("CineCamera")

                @staticmethod
                def add_track(_seq, _track_cls):
                    return _DummyObj("CameraCutTrack")

            class MovieSceneBindingExtensions:
                @staticmethod
                def is_valid(_binding):
                    return True

                @staticmethod
                def add_track(_binding, _track_cls):
                    return _DummyObj("TransformTrack")

            class MovieSceneTrackExtensions:
                @staticmethod
                def add_section(_track):
                    return _DummyObj("Section")

            class MovieSceneSectionExtensions:
                @staticmethod
                def set_range(_sec, _s, _e):
                    pass

                @staticmethod
                def get_numeric_channels(_sec):
                    return [
                        _DummyObj(n)
                        for n in ("Location.X", "Location.Y", "Location.Z", "Rotation.X", "Rotation.Y", "Rotation.Z")
                    ]

                @staticmethod
                def add_double_key(_ch, _frame, _val):
                    return _DummyObj("Key")

                @staticmethod
                def set_camera_cut_binding(_sec, _binding):
                    pass

        with tempfile.TemporaryDirectory() as tmpdir:
            ctx = _DummyCtx(tmpdir)
            with mock.patch.object(SS, "unreal", _FakeUnreal):
                report = SS.run(ctx, opts=object())
            self.assertEqual(ctx.errors, [])
            self.assertEqual(report["ok_count"], 3)
            report_file = Path(tmpdir) / "sequencer-setup-report.json"
            self.assertTrue(report_file.exists())
            parsed = json.loads(report_file.read_text(encoding="utf-8"))
            self.assertEqual(parsed["total_beats"], 3)
            self.assertEqual([s["keys_written"] for s in parsed["sequences"]], [18, 18, 18])


if __name__ == "__main__":
    unittest.main()
