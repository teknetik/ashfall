"""-ExecutePythonScript entry: UnrealEditor-Cmd <uproject> -ExecutePythonScript="<this file> --steps ... --tag ..."

The editor puts <Project>/Content/Python on sys.path; the explicit insert keeps this working if that changes.
Arguments reach sys.argv through PythonScriptPlugin's FPythonScopedArgv (PythonScriptPlugin.cpp).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Content" / "Python"))

from ashfall import run_pass  # noqa: E402

run_pass.main(sys.argv[1:])
