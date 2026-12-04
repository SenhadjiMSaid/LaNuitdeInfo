#!/usr/bin/env python3
"""GreenSkill measure: run a workload command repeatedly and record resource usage.

Language-agnostic: the workload is any command (python x.py, node x.js, dotnet run -c Release, ...).
Uses exact OS accounting rather than polling wherever the platform offers it:

* Windows: the command runs inside a Job Object -> total user/kernel CPU of the whole process tree,
  I/O operation/byte counters, peak private commit of the tree, peak working set of the root process.
* Linux/macOS: os.wait4() rusage of the child (includes descendants it waited for) -> user/sys CPU,
  peak RSS, block I/O operations; Linux RAPL package energy when /sys/class/powercap is readable.
* Everywhere: monotonic wall-clock time, exit code, SHA-256 of stdout (to detect behaviour changes),
  and optional application-level metrics written by the workload itself (see --help, "Custom metrics").

Examples
  python measure.py --label baseline --runs 10 --warmup 2 --out .greenskill/baseline.json -- python app.py data.csv
  python measure.py --label candidate --runs 10 --out .greenskill/candidate.json --shell "npm run bench"

Custom metrics: each run gets the environment variable GREENSKILL_METRICS_FILE pointing to a fresh
path. If the workload writes a JSON object of numbers there (e.g. {"http_requests": 3, "sql_queries": 1}),
they are recorded with provenance "instrumented".
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import VERSION, dump_json, environment_fingerprint  # noqa: E402

IS_WINDOWS = os.name == "nt"

# metric name -> (unit, provenance, method)
METRIC_INFO = {
    "wall_time_s": ("s", "measured", "time.perf_counter around the whole process lifetime (includes startup)"),
    "cpu_user_s": ("s", "measured", "OS accounting: user-mode CPU time of the process tree"),
    "cpu_system_s": ("s", "measured", "OS accounting: kernel-mode CPU time of the process tree"),
    "cpu_total_s": ("s", "measured", "cpu_user_s + cpu_system_s"),
    "peak_rss_mb": ("MiB", "measured", ""),
    "peak_tree_commit_mb": ("MiB", "measured", "Windows Job Object PeakJobMemoryUsed (private committed memory of the whole tree)"),
    "io_read_ops": ("ops", "measured", ""),
    "io_write_ops": ("ops", "measured", ""),
    "io_read_mb": ("MiB", "measured", ""),
    "io_write_mb": ("MiB", "measured", ""),
    "energy_pkg_j": ("J", "measured", "Linux RAPL package energy delta; SYSTEM-WIDE (includes other processes), not attributed to the workload"),
}


# --------------------------------------------------------------------------------------- Windows
if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class JOBOBJECT_BASIC_ACCOUNTING_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
            ("ThisPeriodTotalUserTime", ctypes.c_longlong), ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
            ("TotalPageFaultCount", wintypes.DWORD), ("TotalProcesses", wintypes.DWORD),
            ("ActiveProcesses", wintypes.DWORD), ("TotalTerminatedProcesses", wintypes.DWORD)]

    class JOBOBJECT_BASIC_AND_IO_ACCOUNTING_INFORMATION(ctypes.Structure):
        _fields_ = [("BasicInfo", JOBOBJECT_BASIC_ACCOUNTING_INFORMATION), ("IoInfo", IO_COUNTERS)]

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION), ("IoInfo", IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD, wintypes.LPVOID]
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wintypes.DWORD]

    class WinJob:
        """Job Object wrapper: exact CPU/IO accounting for a process tree, kill-on-close."""

        def __init__(self) -> None:
            self.handle = _k32.CreateJobObjectW(None, None)
            if not self.handle:
                raise OSError(ctypes.get_last_error(), "CreateJobObjectW failed")
            ext = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            ext.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            _k32.SetInformationJobObject(self.handle, 9, ctypes.byref(ext), ctypes.sizeof(ext))

        def assign(self, proc: subprocess.Popen) -> bool:
            return bool(_k32.AssignProcessToJobObject(self.handle, int(proc._handle)))  # noqa: SLF001

        def kill(self) -> None:
            _k32.TerminateJobObject(self.handle, 1)

        def accounting(self) -> dict:
            acc = JOBOBJECT_BASIC_AND_IO_ACCOUNTING_INFORMATION()
            ext = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            _k32.QueryInformationJobObject(self.handle, 8, ctypes.byref(acc), ctypes.sizeof(acc), None)
            _k32.QueryInformationJobObject(self.handle, 9, ctypes.byref(ext), ctypes.sizeof(ext), None)
            b, io = acc.BasicInfo, acc.IoInfo
            return {
                "cpu_user_s": b.TotalUserTime / 1e7,
                "cpu_system_s": b.TotalKernelTime / 1e7,
                "io_read_ops": io.ReadOperationCount,
                "io_write_ops": io.WriteOperationCount,
                "io_read_mb": io.ReadTransferCount / 2**20,
                "io_write_mb": io.WriteTransferCount / 2**20,
                "peak_tree_commit_mb": ext.PeakJobMemoryUsed / 2**20,
                "_processes": b.TotalProcesses,
            }

        def close(self) -> None:
            _k32.CloseHandle(self.handle)

    def win_peak_working_set_mb(proc: subprocess.Popen) -> float | None:
        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        if _k32.K32GetProcessMemoryInfo(int(proc._handle), ctypes.byref(pmc), pmc.cb):  # noqa: SLF001
            return pmc.PeakWorkingSetSize / 2**20
        return None


# --------------------------------------------------------------------------------------- RAPL
RAPL_DIR = Path("/sys/class/powercap/intel-rapl:0")


def rapl_read() -> tuple[int, int] | None:
    try:
        return int((RAPL_DIR / "energy_uj").read_text()), int((RAPL_DIR / "max_energy_range_uj").read_text())
    except (OSError, ValueError):
        return None


# --------------------------------------------------------------------------------------- runner
def _reader(stream, sink: list[bytes]) -> None:
    for chunk in iter(lambda: stream.read(65536), b""):
        sink.append(chunk)
    stream.close()


def run_once(argv: list[str] | str, shell: bool, cwd: str | None, env: dict, timeout: float) -> dict:
    """Run the command once and return raw metrics for this run."""
    metrics_file = Path(tempfile.gettempdir()) / f"greenskill-metrics-{os.getpid()}-{time.perf_counter_ns()}.json"
    run_env = {**env, "GREENSKILL_METRICS_FILE": str(metrics_file)}
    out_chunks: list[bytes] = []
    err_chunks: list[bytes] = []
    rec: dict = {"timed_out": False}
    rapl0 = rapl_read()
    popen_kw: dict = dict(cwd=cwd, env=run_env, shell=shell, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if not IS_WINDOWS:
        popen_kw["start_new_session"] = True  # own process group -> kill the whole tree on timeout
    job = WinJob() if IS_WINDOWS else None
    t0 = time.perf_counter()
    proc = subprocess.Popen(argv, **popen_kw)
    if job is not None:
        rec["tree_accounting"] = job.assign(proc)
    threads = [threading.Thread(target=_reader, args=(proc.stdout, out_chunks), daemon=True),
               threading.Thread(target=_reader, args=(proc.stderr, err_chunks), daemon=True)]
    for t in threads:
        t.start()

    def _kill() -> None:
        rec["timed_out"] = True
        if job is not None:
            job.kill()
        else:
            try:
                os.killpg(proc.pid, 9)
            except OSError:
                pass

    timer = threading.Timer(timeout, _kill)
    timer.start()
    try:
        if IS_WINDOWS:
            proc.wait()
            t1 = time.perf_counter()
            rc = proc.returncode
            acc = job.accounting()
            rec["_processes"] = acc.pop("_processes")
            rec.update(acc)
            rec["peak_rss_mb"] = win_peak_working_set_mb(proc)
            rec["_peak_rss_method"] = "Windows PeakWorkingSetSize of the root process (exact; children not included - see peak_tree_commit_mb)"
            rec["_io_method"] = "Windows Job Object I/O counters for the tree (files, pipes, devices; includes OS cache hits - not physical disk)"
        else:
            _, status, ru = os.wait4(proc.pid, 0)
            t1 = time.perf_counter()
            rc = os.waitstatus_to_exitcode(status)
            proc.returncode = rc
            rec["cpu_user_s"] = ru.ru_utime
            rec["cpu_system_s"] = ru.ru_stime
            rss_bytes = ru.ru_maxrss if sys.platform == "darwin" else ru.ru_maxrss * 1024
            rec["peak_rss_mb"] = rss_bytes / 2**20
            rec["_peak_rss_method"] = "getrusage ru_maxrss via wait4 (exact peak of the largest process in the waited tree)"
            rec["io_read_ops"] = ru.ru_inblock
            rec["io_write_ops"] = ru.ru_oublock
            rec["_io_method"] = "getrusage block input/output operations (only I/O that reached the block layer; cache hits excluded)"
    finally:
        timer.cancel()
        for t in threads:
            t.join(timeout=10)
        if job is not None:
            job.close()
    rapl1 = rapl_read()
    if rapl0 and rapl1:
        delta = rapl1[0] - rapl0[0]
        if delta < 0:
            delta += rapl0[1]
        rec["energy_pkg_j"] = delta / 1e6
    rec["wall_time_s"] = t1 - t0
    rec["exit_code"] = rc
    if "cpu_user_s" in rec:
        rec["cpu_total_s"] = rec["cpu_user_s"] + rec["cpu_system_s"]
    stdout = b"".join(out_chunks)
    rec["stdout_sha256"] = hashlib.sha256(stdout.replace(b"\r\n", b"\n")).hexdigest()
    rec["stdout_bytes"] = len(stdout)
    rec["stdout_head"] = stdout[:400].decode("utf-8", "replace")
    rec["stderr_tail"] = b"".join(err_chunks)[-800:].decode("utf-8", "replace")
    if metrics_file.exists():
        try:
            custom = json.loads(metrics_file.read_text(encoding="utf-8"))
            rec["custom"] = {k: float(v) for k, v in custom.items() if isinstance(v, (int, float))}
        except (OSError, ValueError) as exc:
            rec["custom_error"] = f"unreadable GREENSKILL_METRICS_FILE: {exc}"
        finally:
            metrics_file.unlink(missing_ok=True)
    return rec


def describe(values: list[float]) -> dict:
    vals = sorted(values)
    n = len(vals)
    med = statistics.median(vals)
    mean = statistics.fmean(vals)
    sd = statistics.stdev(vals) if n > 1 else 0.0
    q1, q3 = (statistics.quantiles(vals, n=4, method="inclusive")[i] for i in (0, 2)) if n > 1 else (med, med)
    return {
        "n": n, "median": med, "mean": mean, "stdev": sd, "min": vals[0], "max": vals[-1],
        "iqr": q3 - q1, "cv": (sd / mean) if mean else 0.0,
    }


def aggregate(records: list[dict]) -> dict:
    metrics: dict = {}
    names = [m for m in METRIC_INFO if any(r.get(m) is not None for r in records)]
    for name in names:
        vals = [r[name] for r in records if r.get(name) is not None]
        if len(vals) != len(records):
            continue  # metric not available for every run -> do not aggregate partial data
        unit, prov, method = METRIC_INFO[name]
        if name == "peak_rss_mb":
            method = records[0].get("_peak_rss_method", "")
        if name.startswith("io_"):
            method = records[0].get("_io_method", "")
        metrics[name] = {"unit": unit, "provenance": prov, "method": method, "values": vals, "stats": describe(vals)}
    custom_names = sorted({k for r in records for k in r.get("custom", {})})
    for name in custom_names:
        vals = [r.get("custom", {}).get(name) for r in records]
        if any(v is None for v in vals):
            continue
        metrics[name] = {"unit": "count", "provenance": "instrumented",
                         "method": "reported by the workload through GREENSKILL_METRICS_FILE",
                         "values": vals, "stats": describe(vals)}
    return metrics


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", default="run", help="name of this measurement (e.g. baseline, candidate)")
    ap.add_argument("--runs", type=int, default=10, help="measured repetitions (default 10; >=5 recommended)")
    ap.add_argument("--warmup", type=int, default=1, help="unmeasured warm-up runs (default 1)")
    ap.add_argument("--timeout", type=float, default=300, help="per-run timeout in seconds (default 300)")
    ap.add_argument("--cwd", help="working directory for the command")
    ap.add_argument("--env", action="append", default=[], metavar="KEY=VALUE", help="extra environment variable (repeatable)")
    ap.add_argument("--shell", metavar="COMMAND", help="run COMMAND through the system shell instead of argv after --")
    ap.add_argument("--allow-failure", action="store_true", help="record non-zero exit codes instead of aborting")
    ap.add_argument("--out", help="write JSON here (default: stdout)")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="-- command and arguments")
    a = ap.parse_args(argv)

    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not a.shell and not cmd:
        ap.error("give the workload after `--`, or use --shell")
    if a.runs < 1 or a.warmup < 0:
        ap.error("--runs must be >= 1 and --warmup >= 0")
    if a.shell:
        argv_, shell = a.shell, True
    else:
        exe = shutil.which(cmd[0], path=os.environ.get("PATH")) or cmd[0]
        argv_, shell = [exe, *cmd[1:]], False
    env = dict(os.environ)
    for kv in a.env:
        k, _, v = kv.partition("=")
        env[k] = v

    def fail(msg: str, rec: dict) -> int:
        dump_json({"schema": "greenskill.measurement/1", "label": a.label, "error": msg,
                   "exit_code": rec.get("exit_code"), "timed_out": rec.get("timed_out"),
                   "stderr_tail": rec.get("stderr_tail")}, a.out)
        print(f"measure: {msg}", file=sys.stderr)
        return 2

    for i in range(a.warmup):
        rec = run_once(argv_, shell, a.cwd, env, a.timeout)
        if rec["timed_out"]:
            return fail(f"warm-up run {i + 1} timed out after {a.timeout}s", rec)
        if rec["exit_code"] != 0 and not a.allow_failure:
            return fail(f"warm-up run {i + 1} exited with code {rec['exit_code']}", rec)

    records = []
    for i in range(a.runs):
        rec = run_once(argv_, shell, a.cwd, env, a.timeout)
        if rec["timed_out"]:
            return fail(f"run {i + 1} timed out after {a.timeout}s", rec)
        if rec["exit_code"] != 0 and not a.allow_failure:
            return fail(f"run {i + 1} exited with code {rec['exit_code']}", rec)
        records.append(rec)
        print(f"  [{a.label}] run {i + 1}/{a.runs}: wall {rec['wall_time_s']:.3f}s"
              + (f", cpu {rec['cpu_total_s']:.3f}s" if "cpu_total_s" in rec else ""), file=sys.stderr)

    hashes = sorted({r["stdout_sha256"] for r in records})
    unavailable = {m: "not provided by this OS / platform" for m in METRIC_INFO if m not in aggregate(records)}
    if "energy_pkg_j" in unavailable:
        unavailable["energy_pkg_j"] = ("no readable RAPL counter (Linux /sys/class/powercap); energy is NOT estimated "
                                       "from time - use an external meter or CodeCarbon if energy figures are required")
    result = {
        "schema": "greenskill.measurement/1",
        "tool": f"greenskill measure.py {VERSION}",
        "label": a.label,
        "command": a.shell if a.shell else cmd,
        "shell": shell,
        "cwd": str(Path(a.cwd).resolve()) if a.cwd else os.getcwd(),
        "runs": a.runs,
        "warmup": a.warmup,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "environment": environment_fingerprint(),
        "exit_codes": sorted({r["exit_code"] for r in records}),
        "stdout": {"sha256": hashes, "deterministic": len(hashes) == 1, "bytes": records[0]["stdout_bytes"],
                   "head": records[0]["stdout_head"]},
        "tree_accounting": records[0].get("tree_accounting"),
        "metrics": aggregate(records),
        "unavailable": unavailable,
        "notes": [
            "wall_time_s includes interpreter/runtime start-up; make the workload long enough (>= ~0.5 s) for code changes to dominate.",
            "Faster is not automatically greener: compare CPU time, memory and I/O, not only wall time.",
        ],
    }
    if any(math.isnan(v) for m in result["metrics"].values() for v in m["values"]):
        result["notes"].append("some values were NaN")
    dump_json(result, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
