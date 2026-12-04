#!/usr/bin/env python3
"""GreenSkill discover: profile a repository (languages, frameworks, manifests, tests, benchmarks).

Read-only and deterministic: it inspects file names and manifest contents, it never runs project code.
Dependency, build-output and VCS directories are skipped, as are paths ignored by git when the target
is inside a git work tree.

Example:  python discover.py path/to/project [--out .greenskill/project.json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ inside the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import EXCLUDED_DIRS, VERSION, dump_json  # noqa: E402

EXT_LANG = {
    ".py": "python", ".pyw": "python", ".ipynb": "python-notebook",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".mts": "typescript", ".cts": "typescript", ".tsx": "typescript",
    ".cs": "csharp", ".java": "java", ".kt": "kotlin", ".kts": "kotlin", ".scala": "scala",
    ".go": "go", ".rs": "rust", ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".hpp": "cpp",
    ".php": "php", ".rb": "ruby", ".swift": "swift", ".dart": "dart", ".lua": "lua", ".ex": "elixir",
    ".vue": "vue", ".svelte": "svelte", ".html": "html", ".css": "css", ".scss": "css", ".sql": "sql",
    ".sh": "shell", ".ps1": "powershell",
}
# Languages with tested GreenSkill ast-grep rule packs.
RULE_PACKS = {"csharp", "python", "javascript", "typescript", "java", "php"}

MANIFESTS = {
    "package.json": "node", "pyproject.toml": "python", "requirements.txt": "python", "setup.py": "python",
    "setup.cfg": "python", "Pipfile": "python", "poetry.lock": "python", "environment.yml": "python",
    "pom.xml": "maven", "build.gradle": "gradle", "build.gradle.kts": "gradle", "go.mod": "go",
    "Cargo.toml": "cargo", "CMakeLists.txt": "cmake", "Makefile": "make", "composer.json": "composer",
    "Gemfile": "bundler", "Dockerfile": "docker", "docker-compose.yml": "docker-compose",
    "compose.yaml": "docker-compose", "pubspec.yaml": "dart", "mix.exs": "elixir",
}
MANIFEST_SUFFIX = {".csproj": "dotnet", ".sln": "dotnet", ".fsproj": "dotnet", ".vbproj": "dotnet"}

FRAMEWORK_MARKERS = {  # (dependency-name regex) -> framework
    "node": {r"^react$": "React", r"^next$": "Next.js", r"^vue$": "Vue", r"^nuxt": "Nuxt", r"^@angular/core$": "Angular",
             r"^svelte$": "Svelte", r"^express$": "Express", r"^fastify$": "Fastify", r"^@nestjs/core$": "NestJS",
             r"^koa$": "Koa", r"^prisma$|^@prisma/client$": "Prisma", r"^mongoose$": "Mongoose",
             r"^sequelize$": "Sequelize", r"^typeorm$": "TypeORM", r"^axios$": "axios", r"^vite$": "Vite",
             r"^webpack$": "webpack", r"^jest$": "Jest", r"^vitest$": "Vitest", r"^mocha$": "Mocha",
             r"^@playwright/test$": "Playwright", r"^cypress$": "Cypress", r"^benchmark$|^tinybench$": "benchmark lib"},
    "python": {r"^django$": "Django", r"^flask$": "Flask", r"^fastapi$": "FastAPI", r"^sqlalchemy$": "SQLAlchemy",
               r"^pandas$": "pandas", r"^numpy$": "NumPy", r"^requests$": "requests", r"^httpx$": "httpx",
               r"^aiohttp$": "aiohttp", r"^celery$": "Celery", r"^pytest$": "pytest", r"^torch$": "PyTorch",
               r"^tensorflow$": "TensorFlow", r"^scikit-learn$": "scikit-learn", r"^streamlit$": "Streamlit",
               r"^pytest-benchmark$": "pytest-benchmark", r"^openai$|^anthropic$": "LLM SDK"},
    "dotnet": {r"^Microsoft\.AspNetCore": "ASP.NET Core", r"^Microsoft\.EntityFrameworkCore": "Entity Framework Core",
               r"^Dapper$": "Dapper", r"^BenchmarkDotNet$": "BenchmarkDotNet", r"^xunit": "xUnit",
               r"^NUnit$": "NUnit", r"^MSTest": "MSTest", r"^Newtonsoft\.Json$": "Newtonsoft.Json"},
    "composer": {r"^laravel/framework$": "Laravel", r"^symfony/": "Symfony", r"^doctrine/orm$": "Doctrine",
                 r"^guzzlehttp/guzzle$": "Guzzle", r"^phpunit/phpunit$": "PHPUnit"},
    "maven": {r"spring-boot": "Spring Boot", r"hibernate": "Hibernate", r"junit": "JUnit", r"jmh": "JMH"},
    "gradle": {r"spring-boot": "Spring Boot", r"hibernate": "Hibernate", r"junit": "JUnit", r"jmh": "JMH"},
}


def git_ignored(root: Path, paths: list[str]) -> set[str]:
    """Paths (relative, posix) that git ignores; empty set when git or a work tree is unavailable."""
    if not paths:
        return set()
    try:
        inside = subprocess.run(["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"],
                                capture_output=True, text=True, timeout=20)
        if inside.returncode != 0:
            return set()
        out = subprocess.run(["git", "-C", str(root), "check-ignore", "--stdin"], input="\n".join(paths),
                             capture_output=True, text=True, timeout=60)
        return {line.strip() for line in out.stdout.splitlines() if line.strip()}
    except (OSError, subprocess.TimeoutExpired):
        return set()


def walk(root: Path, max_files: int = 50000):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS and not d.startswith(".")]
        for f in filenames:
            files.append(Path(dirpath) / f)
            if len(files) >= max_files:
                return files, True
    return files, False


def is_generated(path: Path) -> bool:
    name = path.name.lower()
    return (name.endswith((".min.js", ".min.css", ".bundle.js", ".map", ".designer.cs", ".g.cs", ".g.i.cs", "_pb2.py"))
            or name in {"package-lock.json", "yarn.lock", "pnpm-lock.yaml"})


def read(path: Path, limit: int = 400_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def deps_of(manifest: Path, kind: str) -> list[str]:
    text = read(manifest)
    try:
        if manifest.name == "package.json":
            d = json.loads(text)
            return sorted({*d.get("dependencies", {}), *d.get("devDependencies", {}), *d.get("peerDependencies", {})})
        if manifest.name == "composer.json":
            d = json.loads(text)
            return sorted({*d.get("require", {}), *d.get("require-dev", {})})
    except ValueError:
        return []
    if kind == "dotnet":
        return re.findall(r'<PackageReference\s+Include="([^"]+)"', text)
    if manifest.name == "requirements.txt":
        return [re.split(r"[<>=~!\[; ]", line.strip(), 1)[0].lower() for line in text.splitlines()
                if line.strip() and not line.startswith(("#", "-"))]
    if manifest.name in ("pyproject.toml", "Pipfile", "setup.py", "setup.cfg"):
        return [m.lower() for m in re.findall(r'["\']([A-Za-z0-9_.\-]+)\s*(?:[<>=~!\[;]|["\'])', text)]
    if kind in ("maven", "gradle"):
        return re.findall(r"<artifactId>([^<]+)</artifactId>", text) + re.findall(r"['\"]([\w.\-]+:[\w.\-]+)(?::[\w.\-]+)?['\"]", text)
    return []


def test_commands(root: Path, manifests: list[dict]) -> list[dict]:
    cmds = []
    for m in manifests:
        p = root / m["path"]
        d = p.parent.relative_to(root).as_posix() or "."
        if p.name == "package.json":
            try:
                scripts = json.loads(read(p)).get("scripts", {})
            except ValueError:
                scripts = {}
            for k, v in scripts.items():
                if k == "test" or k.startswith(("test:", "bench")) or k in ("benchmark", "perf"):
                    cmds.append({"dir": d, "command": f"npm run {k}", "defined_as": v,
                                 "kind": "benchmark" if "bench" in k or k == "perf" else "test"})
        elif m["ecosystem"] == "python" and p.name in ("pyproject.toml", "setup.cfg", "requirements.txt"):
            if any((p.parent / t).exists() for t in ("tests", "test")) or "pytest" in read(p):
                cmds.append({"dir": d, "command": "python -m pytest -q", "kind": "test"})
        elif m["ecosystem"] == "dotnet" and p.suffix in (".sln", ".csproj"):
            if p.suffix == ".sln" or re.search(r"xunit|nunit|mstest|Microsoft\.NET\.Test\.Sdk", read(p), re.I):
                cmds.append({"dir": d, "command": f"dotnet test {p.name}", "kind": "test"})
        elif m["ecosystem"] == "maven":
            cmds.append({"dir": d, "command": "mvn -q test", "kind": "test"})
        elif m["ecosystem"] == "gradle":
            cmds.append({"dir": d, "command": "gradle test", "kind": "test"})
        elif m["ecosystem"] == "go":
            cmds.append({"dir": d, "command": "go test ./...", "kind": "test"})
            cmds.append({"dir": d, "command": "go test -bench=. -benchmem ./...", "kind": "benchmark"})
        elif m["ecosystem"] == "cargo":
            cmds.append({"dir": d, "command": "cargo test", "kind": "test"})
        elif m["ecosystem"] == "composer" and "phpunit" in read(p):
            cmds.append({"dir": d, "command": "vendor/bin/phpunit", "kind": "test"})
    return cmds


def discover(root: Path) -> dict:
    files, truncated = walk(root)
    rel = [f.relative_to(root).as_posix() for f in files]
    ignored = git_ignored(root, rel)
    lang_files: Counter = Counter()
    lang_lines: Counter = Counter()
    manifests, generated, test_files, bench_files = [], 0, 0, []
    for f, r in zip(files, rel):
        if r in ignored:
            continue
        if is_generated(f):
            generated += 1
            continue
        kind = MANIFESTS.get(f.name) or MANIFEST_SUFFIX.get(f.suffix)
        if kind:
            manifests.append({"path": r, "ecosystem": {"node": "node", "maven": "maven", "gradle": "gradle"}.get(kind, kind)})
        lang = EXT_LANG.get(f.suffix.lower())
        if lang:
            lang_files[lang] += 1
            if f.stat().st_size < 2_000_000:
                lang_lines[lang] += read(f).count("\n")
            low = r.lower()
            if re.search(r"(^|/)(tests?|__tests__|spec)(/|$)|(_test|\.test|\.spec|tests?)\.\w+$|^test_", low):
                test_files += 1
            if re.search(r"bench", low):
                bench_files.append(r)
    eco_map = {"node": "node", "python": "python", "dotnet": "dotnet", "composer": "composer", "maven": "maven", "gradle": "gradle"}
    frameworks = set()
    for m in manifests:
        eco = eco_map.get(m["ecosystem"])
        if not eco:
            continue
        for dep in deps_of(root / m["path"], m["ecosystem"]):
            for pat, fw in FRAMEWORK_MARKERS.get(eco, {}).items():
                if re.search(pat, dep, re.I):
                    frameworks.add(fw)
    languages = [{"language": lang, "files": n, "lines": lang_lines[lang],
                  "greenskill_rules": lang in RULE_PACKS}
                 for lang, n in lang_files.most_common()]
    ci = [r for r in rel if r.startswith((".github/workflows/", ".gitlab-ci", "azure-pipelines", ".circleci/", "Jenkinsfile"))]
    subprojects = sorted({str(Path(m["path"]).parent.as_posix()) for m in manifests})
    return {
        "schema": "greenskill.project/1",
        "tool": f"greenskill discover.py {VERSION}",
        "root": str(root.resolve()),
        "languages": languages,
        "rule_coverage": {
            "deterministic_rules": [l["language"] for l in languages if l["greenskill_rules"]],
            "semantic_review_only": [l["language"] for l in languages if not l["greenskill_rules"]],
        },
        "frameworks": sorted(frameworks),
        "manifests": manifests,
        "subprojects": subprojects,
        "monorepo": len(subprojects) > 1,
        "test_commands": test_commands(root, manifests),
        "test_file_count": test_files,
        "benchmark_files": bench_files[:50],
        "ci_files": ci,
        "skipped": {"excluded_dirs": sorted(EXCLUDED_DIRS), "git_ignored_files": len(ignored),
                    "generated_files": generated, "truncated_at_50000_files": truncated},
        "warnings": ["test/benchmark commands are suggestions inferred from manifests: confirm them before running"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?", default=".", help="project root (default: current directory)")
    ap.add_argument("--out", help="write JSON here (default stdout)")
    a = ap.parse_args(argv)
    root = Path(a.path)
    if not root.is_dir():
        ap.error(f"not a directory: {root}")
    dump_json(discover(root), a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
