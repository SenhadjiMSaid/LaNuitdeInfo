import sys
sys.dont_write_bytecode = True  # never leave __pycache__ inside the installable skill folder

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "greenskill-analyser"
SCRIPTS = SKILL / "scripts"


def run_script(name, *args, cwd=None, check=True):
    proc = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=cwd)
    if check and proc.returncode != 0:
        raise AssertionError(f"{name} {args} failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    return proc


@pytest.fixture
def script():
    return run_script


def measurement(label="m", runs=5, metrics=None, stdout_hash="aaa", exit_codes=(0,), command=("python", "w.py")):
    """Build a synthetic measure.py result."""
    metrics = metrics or {}
    return {
        "schema": "greenskill.measurement/1", "label": label, "command": list(command), "runs": runs,
        "exit_codes": list(exit_codes), "stdout": {"sha256": [stdout_hash], "deterministic": True},
        "environment": {"os": "test"}, "unavailable": {"energy_pkg_j": "n/a"},
        "metrics": {k: {"unit": u, "provenance": p, "method": "", "values": v} for k, (u, p, v) in metrics.items()},
    }


def write(path: Path, data) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path
