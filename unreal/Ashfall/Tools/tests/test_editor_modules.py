"""Static guards for the editor-only modules (they cannot run without Unreal).

1. Every module imports against a stub `unreal` module (catches import-time mistakes).
2. No function reads a global name that is neither defined, imported nor a builtin (a cheap pyflakes stand-in).
"""
import ast
import builtins
import importlib
import sys
import types
import unittest
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parents[2] / "Content" / "Python"
sys.path.insert(0, str(PKG_DIR))

EDITOR_MODULES = ("ue", "interchange", "import_meshes", "import_textures", "build_materials", "import_data",
                  "import_characters", "place_scene", "calibrate", "verify", "run_pass", "inspect_assets", "capture")


class _Stub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return type(name, (), {})


def _module_globals(tree):
    names = set(dir(builtins)) | {"__file__", "__name__"}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Import):
            names.update(a.asname or a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.update(a.asname or a.name for a in node.names)
        elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.For, ast.With, ast.comprehension)):
            for t in ast.walk(node):
                if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store):
                    names.add(t.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, ast.NamedExpr):
            names.add(node.target.id)
    return names


class EditorModules(unittest.TestCase):
    def setUp(self):
        self._saved = sys.modules.get("unreal")
        sys.modules["unreal"] = _Stub("unreal")

    def tearDown(self):
        if self._saved is None:
            sys.modules.pop("unreal", None)
        else:
            sys.modules["unreal"] = self._saved
        for m in list(sys.modules):
            if m.startswith("ashfall.") and m.split(".")[1] in EDITOR_MODULES:
                del sys.modules[m]

    def test_import_with_stub(self):
        for name in EDITOR_MODULES:
            importlib.import_module("ashfall." + name)

    def test_no_undefined_names(self):
        problems = []
        for f in sorted((PKG_DIR / "ashfall").glob("*.py")):
            tree = ast.parse(f.read_text(), str(f))
            known = _module_globals(tree)
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in known:
                    problems.append("%s:%d %s" % (f.name, node.lineno, node.id))
        self.assertEqual(problems, [])

    def test_run_pass_arguments(self):
        from ashfall import run_pass
        o = run_pass.parse(["--steps", "meshes,place", "--only-slice", "--limit", "5"])
        self.assertEqual(o.step_list, ["meshes", "place"])
        self.assertTrue(o.only_slice)
        with self.assertRaises(SystemExit):
            run_pass.parse(["--steps", "meshes,bogus"])


if __name__ == "__main__":
    unittest.main()
