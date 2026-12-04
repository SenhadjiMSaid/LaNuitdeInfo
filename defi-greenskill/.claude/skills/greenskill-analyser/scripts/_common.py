"""Shared helpers for GreenSkill scripts (stdlib only; psutil optional)."""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep the installed skill folder clean (no __pycache__)

SKILL_DIR = Path(__file__).resolve().parent.parent
VERSION = "1.0.0"

# Directories never worth analysing (dependencies, build output, VCS, caches).
EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "vendor", ".venv", "venv", "env",
    "__pycache__", ".mypy_cache", ".pytest_cache", ".tox", ".nox", "dist", "build", "out", "bin", "obj",
    "target", ".gradle", ".idea", ".vs", ".vscode", ".next", ".nuxt", ".svelte-kit", ".angular",
    "coverage", ".coverage", "htmlcov", ".terraform", ".cache", ".parcel-cache", ".turbo", ".greenskill",
    "Pods", "DerivedData", ".dart_tool", "packages",
}


def dump_json(data, path: str | None = None) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False, default=str)
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
        print(text)


def load_json(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def tool_version(cmd: list[str], timeout: float = 20) -> str | None:
    """Return the first output line of `cmd --version`-style invocations, or None if unavailable."""
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    try:
        out = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = (out.stdout or out.stderr or "").strip()
    return text.splitlines()[0] if text and out.returncode == 0 else None


def find_ast_grep() -> list[str] | None:
    """Locate ast-grep. Order: $GREENSKILL_AST_GREP, PATH (ast-grep / sg), local node_modules, npx."""
    env = os.environ.get("GREENSKILL_AST_GREP")
    if env:
        return env.split()
    for name in ("ast-grep", "sg"):
        exe = shutil.which(name)
        if exe and _is_ast_grep([exe]):
            return [exe]
    for base in (Path.cwd(), SKILL_DIR, *SKILL_DIR.parents):
        for cand in ("node_modules/.bin/ast-grep.cmd", "node_modules/.bin/ast-grep"):
            p = base / cand
            if p.exists() and _is_ast_grep([str(p)]):
                return [str(p)]
    npx = shutil.which("npx")
    # @ast-grep/cli ships two binaries (ast-grep, sg): npx needs the package AND the command name.
    if npx and _is_ast_grep([npx, "--yes", "--package", "@ast-grep/cli", "ast-grep"]):
        return [npx, "--yes", "--package", "@ast-grep/cli", "ast-grep"]
    return None


def _is_ast_grep(cmd: list[str]) -> bool:
    try:
        out = subprocess.run([*cmd, "--version"], capture_output=True, text=True, timeout=120)
        return out.returncode == 0 and "ast-grep" in (out.stdout + out.stderr)
    except (OSError, subprocess.TimeoutExpired):
        return False


def environment_fingerprint() -> dict:
    info = {
        "os": platform.system(),
        "os_release": platform.release(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu_count": os.cpu_count(),
        "processor": platform.processor() or None,
    }
    try:
        import psutil  # noqa: WPS433

        info["total_memory_mb"] = round(psutil.virtual_memory().total / 2**20)
        info["cpu_freq_mhz"] = round(psutil.cpu_freq().current) if psutil.cpu_freq() else None
        if hasattr(psutil, "sensors_battery") and psutil.sensors_battery() is not None:
            info["on_battery"] = not psutil.sensors_battery().power_plugged
    except Exception:  # psutil missing or restricted
        pass
    return info
