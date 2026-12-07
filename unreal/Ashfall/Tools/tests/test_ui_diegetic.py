"""Unit tests for ashfall.ui_diegetic pure specs, HLSL builders, -nullrhi guards, and mocked UE runs."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PY_ROOT = Path(__file__).resolve().parents[2] / "Content" / "Python"
if str(PY_ROOT) not in sys.path:
    sys.path.insert(0, str(PY_ROOT))

from ashfall import runctx  # noqa: E402
from ashfall import ui_diegetic as UD  # noqa: E402


class _FakeObj:
    def __init__(self, name="FakeObj"):
        self._name = name
        self.props = {}

    def get_name(self):
        return self._name

    def set_editor_property(self, k, v):
        self.props[k] = v

    def get_editor_property(self, k):
        return self.props.get(k)


class _FakeEnum:
    MD_UI = "MD_UI"
    BLEND_TRANSLUCENT = "BLEND_TRANSLUCENT"
    MSM_UNLIT = "MSM_UNLIT"
    CMOT_FLOAT1 = "CMOT_FLOAT1"
    CMOT_FLOAT2 = "CMOT_FLOAT2"
    CMOT_FLOAT3 = "CMOT_FLOAT3"
    SAMPLERTYPE_COLOR = "SAMPLERTYPE_COLOR"
    MP_EMISSIVE_COLOR = "MP_EMISSIVE_COLOR"
    MP_OPACITY = "MP_OPACITY"


class _FakeUnreal:
    Material = type("Material", (_FakeObj,), {})
    MaterialInstanceConstant = type("MaterialInstanceConstant", (_FakeObj,), {})
    MaterialFactoryNew = lambda self=None: _FakeObj("MaterialFactoryNew")
    MaterialInstanceConstantFactoryNew = lambda self=None: _FakeObj("MICFactory")
    MaterialExpressionTextureCoordinate = type("MaterialExpressionTextureCoordinate", (_FakeObj,), {})
    MaterialExpressionTime = type("MaterialExpressionTime", (_FakeObj,), {})
    MaterialExpressionScalarParameter = type("MaterialExpressionScalarParameter", (_FakeObj,), {})
    MaterialExpressionVectorParameter = type("MaterialExpressionVectorParameter", (_FakeObj,), {})
    MaterialExpressionTextureSampleParameter2D = type("MaterialExpressionTextureSampleParameter2D", (_FakeObj,), {})
    MaterialExpressionCustom = type("MaterialExpressionCustom", (_FakeObj,), {})
    CustomInput = lambda self=None: _FakeObj("CustomInput")
    CustomOutput = lambda self=None: _FakeObj("CustomOutput")
    MaterialDomain = _FakeEnum
    BlendMode = _FakeEnum
    MaterialShadingModel = _FakeEnum
    CustomMaterialOutputType = _FakeEnum
    MaterialSamplerType = _FakeEnum
    MaterialProperty = _FakeEnum

    @staticmethod
    def Name(v):
        return str(v)

    @staticmethod
    def LinearColor(r, g, b, a=1.0):
        return (r, g, b, a)

    def __init__(self, simulate_nullrhi=True, expose_wbp=False):
        self.assets = {}
        self.dirs = set()
        self.saved = []
        self.mi_scalars = {}
        self.mi_vectors = {}
        self.simulate_nullrhi = simulate_nullrhi
        if expose_wbp:
            self.WidgetBlueprint = type("WidgetBlueprint", (_FakeObj,), {})
            self.WidgetBlueprintFactory = lambda: _FakeObj("WidgetBlueprintFactory")

        fake = self

        class _EAL:
            @staticmethod
            def does_asset_exist(path):
                return path in fake.assets

            @staticmethod
            def load_asset(path):
                return fake.assets.get(path)

            @staticmethod
            def does_directory_exist(path):
                return path in fake.dirs

            @staticmethod
            def make_directory(path):
                fake.dirs.add(path)
                return True

            @staticmethod
            def save_loaded_asset(asset, _only_if_dirty=False):
                fake.saved.append(asset.get_name())
                return True

        class _AT:
            @staticmethod
            def create_asset(name, folder, asset_cls, _factory):
                pkg = f"{folder}/{name}"
                obj = asset_cls(name)
                fake.assets[pkg] = obj
                return obj

        class _ATH:
            @staticmethod
            def get_asset_tools():
                return _AT()

        class _MEL:
            @staticmethod
            def delete_all_material_expressions(mat):
                mat.props["expressions"] = []

            @staticmethod
            def create_material_expression(mat, cls, x, y):
                expr = cls(cls.__name__)
                mat.props.setdefault("expressions", []).append(expr)
                return expr

            @staticmethod
            def connect_material_expressions(_src, _o, _dst, _i):
                return True

            @staticmethod
            def connect_material_property(_src, _o, _prop):
                return True

            @staticmethod
            def layout_material_expressions(_mat):
                pass

            @staticmethod
            def recompile_material(_mat):
                if fake.simulate_nullrhi:
                    raise RuntimeError("No renderer available in -nullrhi mode")

            @staticmethod
            def get_material_error_expressions(_mat):
                if fake.simulate_nullrhi:
                    raise RuntimeError("No renderer available in -nullrhi mode")
                return []

            @staticmethod
            def set_material_instance_parent(mi, parent):
                mi.props["parent"] = parent

            @staticmethod
            def clear_all_material_instance_parameters(mi):
                fake.mi_scalars.pop(mi.get_name(), None)
                fake.mi_vectors.pop(mi.get_name(), None)

            @staticmethod
            def set_material_instance_scalar_parameter_value(mi, name, val):
                fake.mi_scalars.setdefault(mi.get_name(), {})[str(name)] = val

            @staticmethod
            def set_material_instance_vector_parameter_value(mi, name, val):
                fake.mi_vectors.setdefault(mi.get_name(), {})[str(name)] = val

            @staticmethod
            def update_material_instance(_mi):
                pass

        self.EditorAssetLibrary = _EAL
        self.AssetToolsHelpers = _ATH
        self.MaterialEditingLibrary = _MEL


class UiDiegeticTests(unittest.TestCase):
    def test_paths_and_parameter_validation(self):
        self.assertEqual(UD.MASTER_MATERIAL_PATH, "/Game/Ashfall/UI/Materials/M_UI_DiegeticGlass")
        self.assertEqual(UD.MATERIAL_INSTANCE_PATH, "/Game/Ashfall/UI/Materials/MI_UI_DiegeticGlass")
        self.assertEqual(
            set(UD.SCALAR_DEFAULTS.keys()),
            {"ScanlineOpacity", "VignetteStrength", "GlitchAmount", "TintAlpha"},
        )
        clamped = UD.validate_shader_parameters({"ScanlineOpacity": 2.5, "GlitchAmount": -0.5})
        self.assertEqual(clamped["ScanlineOpacity"], 1.0)
        self.assertEqual(clamped["GlitchAmount"], 0.0)
        self.assertAlmostEqual(clamped["VignetteStrength"], UD.SCALAR_DEFAULTS["VignetteStrength"])
        self.assertAlmostEqual(clamped["TintAlpha"], UD.SCALAR_DEFAULTS["TintAlpha"])

    def test_hlsl_contains_required_effects_and_parameters(self):
        glitch = UD.build_diegetic_glitch_uv_hlsl()
        comp = UD.build_diegetic_composite_hlsl()
        self.assertIn("GlitchAmount", glitch)
        for token in ("ScanlineOpacity", "VignetteStrength", "GlitchAmount", "TintAlpha", "CyanTint", "AmberTint", "OutOpacity"):
            self.assertIn(token, comp)

    def test_nullrhi_and_audit_helpers(self):
        self.assertTrue(UD.is_no_renderer_error(RuntimeError("cannot compile: no renderer")))
        self.assertFalse(UD.is_no_renderer_error(RuntimeError("syntax error in custom node")))

        with mock.patch.dict(os.environ, {UD.AUDIT_ENV_VAR: "1"}):
            self.assertTrue(UD.is_audit_only(None))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(UD.AUDIT_ENV_VAR, None)
            self.assertFalse(UD.is_audit_only(SimpleNamespace(audit_only=False)))
            self.assertTrue(UD.is_audit_only(SimpleNamespace(audit_only=True)))

    def test_mock_run_nullrhi_writes_report_and_skips_missing_wbp_factory(self):
        fake_unreal = _FakeUnreal(simulate_nullrhi=True, expose_wbp=False)
        with tempfile.TemporaryDirectory() as td:
            ctx = runctx.RunContext(run_dir=td, tag="test-ui-diegetic")
            try:
                with mock.patch.object(runctx, "_unreal", None), mock.patch.object(UD, "unreal", fake_unreal), mock.patch.dict(os.environ, {UD.AUDIT_ENV_VAR: "0"}):
                    report = UD.run(ctx, SimpleNamespace(force=False))
            finally:
                ctx._log.close()

            report_path = Path(td) / "ui-diegetic-report.json"
            self.assertTrue(report_path.exists())
            loaded = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["master_material"]["status"], "created")
            self.assertTrue(loaded["master_material"]["nullrhi_uncompiled"])
            self.assertEqual(loaded["material_instance"]["status"], "created")
            self.assertEqual(loaded["widget_blueprints"]["status"], "skipped")
            self.assertEqual(len(loaded["widget_blueprints"]["skipped"]), 2)
            self.assertEqual(
                set(fake_unreal.mi_scalars["MI_UI_DiegeticGlass"].keys()),
                {"ScanlineOpacity", "VignetteStrength", "GlitchAmount", "TintAlpha"},
            )
            self.assertEqual(report["master_material"]["domain"], "MD_UI")

    def test_mock_run_audit_only_does_not_mutate_assets(self):
        fake_unreal = _FakeUnreal(simulate_nullrhi=True, expose_wbp=False)
        with tempfile.TemporaryDirectory() as td:
            ctx = runctx.RunContext(run_dir=td, tag="test-ui-diegetic-audit")
            try:
                with mock.patch.object(runctx, "_unreal", None), mock.patch.object(UD, "unreal", fake_unreal), mock.patch.dict(os.environ, {UD.AUDIT_ENV_VAR: "1"}):
                    report = UD.run(ctx, SimpleNamespace(force=False))
            finally:
                ctx._log.close()

            self.assertTrue(report["audit_only"])
            self.assertEqual(report["master_material"]["status"], "missing")
            self.assertEqual(report["material_instance"]["status"], "missing")
            self.assertEqual(report["widget_blueprints"]["status"], "audited")
            self.assertEqual(fake_unreal.assets, {})
            self.assertEqual(fake_unreal.saved, [])

    def test_mock_run_raises_on_real_material_error_expressions(self):
        fake_unreal = _FakeUnreal(simulate_nullrhi=False, expose_wbp=True)
        fake_unreal.MaterialEditingLibrary.get_material_error_expressions = staticmethod(lambda _mat: [_FakeObj("BadExpr")])
        with tempfile.TemporaryDirectory() as td:
            ctx = runctx.RunContext(run_dir=td, tag="test-ui-diegetic-err")
            try:
                with mock.patch.object(runctx, "_unreal", None), mock.patch.object(UD, "unreal", fake_unreal), mock.patch.dict(os.environ, {UD.AUDIT_ENV_VAR: "0"}):
                    with self.assertRaises(RuntimeError):
                        UD.run(ctx, SimpleNamespace(force=False))
            finally:
                ctx._log.close()


if __name__ == "__main__":
    unittest.main()
