#!/usr/bin/env python3
"""GreenSkill doctor: report which analysis and measurement capabilities this machine has.

Distinguishes required tools, optional tools and platform capabilities. Never installs anything.
Example:  python doctor.py [--json]
"""
from __future__ import annotations

import argparse
import os
import platform
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import VERSION, dump_json, find_ast_grep, tool_version  # noqa: E402

RUNTIMES = {
    "python": ["python", "--version"], "node": ["node", "--version"], "dotnet": ["dotnet", "--version"],
    "java": ["java", "-version"], "go": ["go", "version"], "cargo": ["cargo", "--version"],
    "php": ["php", "--version"], "ruby": ["ruby", "--version"],
}
OPTIONAL = {
    "git": (["git", "--version"], "change tracking / safe review of GreenSkill edits"),
    "hyperfine": (["hyperfine", "--version"], "alternative statistical benchmark runner for quick CLI comparisons"),
    "py-spy": (["py-spy", "--version"], "sampling profiler for Python hotspots"),
    "scalene": (["scalene", "--version"], "line-level CPU/memory profiler for Python"),
    "dotnet-counters": (["dotnet-counters", "--version"], ".NET runtime counters (GC, allocations)"),
    "dotnet-trace": (["dotnet-trace", "--version"], ".NET CPU traces"),
}


def capabilities() -> dict:
    caps = {}
    if os.name == "nt":
        caps["process_tree_cpu"] = {"available": True, "method": "Windows Job Object accounting (exact, ~15.6 ms tick granularity)"}
        caps["peak_memory"] = {"available": True, "method": "PeakWorkingSetSize (root process) + PeakJobMemoryUsed (tree commit)"}
        caps["io_counters"] = {"available": True, "method": "Job Object I/O counters (includes cache hits)"}
    else:
        caps["process_tree_cpu"] = {"available": True, "method": "wait4 rusage (exact)"}
        caps["peak_memory"] = {"available": True, "method": "ru_maxrss"}
        caps["io_counters"] = {"available": True, "method": "ru_inblock / ru_oublock (block layer only)"}
    rapl = Path("/sys/class/powercap/intel-rapl:0/energy_uj")
    readable = rapl.exists() and os.access(rapl, os.R_OK)
    caps["hardware_energy"] = {
        "available": readable,
        "method": "Linux RAPL package counter (system-wide)" if readable else None,
        "reason": None if readable else ("RAPL counter not present" if not rapl.exists()
                                         else "RAPL counter present but not readable (needs root or a udev rule)"),
    }
    try:
        import psutil  # noqa: F401
        caps["psutil"] = {"available": True}
    except ImportError:
        caps["psutil"] = {"available": False, "reason": "optional; only used for the machine fingerprint"}
    return caps


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    sg = find_ast_grep()
    sg_version = tool_version([*sg, "--version"]) if sg and len(sg) == 1 else ("via npx" if sg else None)
    report = {
        "schema": "greenskill.doctor/1", "tool": f"greenskill doctor.py {VERSION}",
        "platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "required": {
            "python>=3.9": {"available": sys.version_info >= (3, 9), "version": platform.python_version()},
            "ast-grep": {"available": sg is not None, "version": sg_version, "command": " ".join(sg) if sg else None,
                         "install": None if sg else "npm i -g @ast-grep/cli  |  pip install ast-grep-cli  |  cargo install ast-grep --locked",
                         "impact_if_missing": "no deterministic rule scan; GreenSkill falls back to semantic review only"},
        },
        "runtimes": {k: tool_version(v) for k, v in RUNTIMES.items()},
        "optional_tools": {k: {"version": tool_version(cmd), "use": use} for k, (cmd, use) in OPTIONAL.items()},
        "capabilities": capabilities(),
    }
    if a.json:
        dump_json(report)
        return 0
    ok = lambda b: "OK " if b else "-- "  # noqa: E731
    print(f"GreenSkill doctor {VERSION} - {report['platform']}")
    print("Required:")
    for k, v in report["required"].items():
        print(f"  [{ok(v['available'])}] {k} {v.get('version') or ''} {('-> ' + v['install']) if v.get('install') else ''}")
    print("Runtimes (to run and measure workloads):")
    for k, v in report["runtimes"].items():
        print(f"  [{ok(v)}] {k} {v or 'not found'}")
    print("Optional tools:")
    for k, v in report["optional_tools"].items():
        print(f"  [{ok(v['version'])}] {k}: {v['use']}")
    print("Measurement capabilities:")
    for k, v in report["capabilities"].items():
        print(f"  [{ok(v['available'])}] {k}: {v.get('method') or v.get('reason') or ''}")
    return 0 if report["required"]["ast-grep"]["available"] else 1


if __name__ == "__main__":
    sys.exit(main())
