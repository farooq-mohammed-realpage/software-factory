#!/usr/bin/env python3
"""Deterministic helpers for the software-factory skill. Stdlib only.

  python factory.py gates <worktree> --base <ref> [--profile P] [--out F]
  python factory.py route <worktree> --base <ref> [--profile P]
  python factory.py risk  <worktree> --base <ref> --gates F [--profile P]

Each prints JSON. `gates` exits 1 when any gate fails.
"""
import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_PATHS = {
    "frontend": "*.tsx, *.jsx, *.vue, *.svelte, *.css, *.scss, *.less, *.html, *.cshtml, *.razor",
    "sensitive": "*auth*, *crypto*, *secret*, *token*, *password*, *permission*, *.sql, "
                 "*.tf, *.bicep, Dockerfile, *docker-compose*, .github/workflows/*, *pipelines*.yml",
    "migrations": "*migrations/*, *Migrations/*, *.sql",
    "dependencies": "package.json, package-lock.json, yarn.lock, pnpm-lock.yaml, *.csproj, "
                    "Directory.Packages.props, packages.config, requirements*.txt, pyproject.toml, "
                    "poetry.lock, go.mod, go.sum, pom.xml, build.gradle*",
}

# ponytail: regex fallback only catches high-signal shapes; install gitleaks for real coverage.
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    re.compile(r"AccountKey=[A-Za-z0-9+/=]{40,}"),
    re.compile(r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?token)\b\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"),
    re.compile(r"(?i)\b(password|pwd)=[^;'\"\s]{6,};"),
]


# ---------- profile ----------

def parse_profile(text):
    """`## Section` headings with `- key: value` bullets -> {section: {key: value}} (lowercased)."""
    out, section = {}, None
    for line in text.splitlines():
        h = re.match(r"^##\s+(.+?)\s*$", line)
        if h:
            section = h.group(1).strip().lower()
            out.setdefault(section, {})
            continue
        b = re.match(r"^\s*[-*]\s+`?([A-Za-z][\w -]*?)`?\s*:\s*(.+?)\s*$", line)
        if section and b:
            out[section][b.group(1).strip().lower()] = b.group(2).strip().strip("`")
    return out


def load_profile(path):
    p = Path(path)
    return parse_profile(p.read_text(encoding="utf-8")) if p.exists() else {}


def path_patterns(profile, key):
    """Defaults plus whatever the profile's `## Paths` adds for that key."""
    raw = DEFAULT_PATHS.get(key, "") + "," + profile.get("paths", {}).get(key, "")
    return [p.strip().strip("`") for p in raw.split(",") if p.strip()]


def matches(path, patterns):
    path = path.replace("\\", "/")
    name = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(path, p) or fnmatch.fnmatch(name, p) for p in patterns)


# ---------- git ----------

def git(worktree, *args):
    r = subprocess.run(["git", "-C", str(worktree), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


# The factory's own trail rides on the branch; it is not product code, so it never counts toward routing or risk.
TRAIL_PREFIXES = ("docs/adlc/", ".factory/")


def diff_stats(worktree, base):
    """[(path, added, deleted)] for base...HEAD, excluding the factory trail. Binary files count as 0 lines."""
    rows = []
    for line in git(worktree, "diff", "--numstat", f"{base}...HEAD").splitlines():
        a, d, path = line.split("\t", 2)
        if path.startswith(TRAIL_PREFIXES):
            continue
        rows.append((path, int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0))
    return rows


# ---------- route ----------

def route(files, profile):
    reviewers = ["code-reviewer"]
    if any(matches(f, path_patterns(profile, "sensitive") + path_patterns(profile, "dependencies"))
           for f in files):
        reviewers.append("security-reviewer")
    if any(matches(f, path_patterns(profile, "frontend")) for f in files):
        reviewers += ["ux-reviewer", "ui-reviewer"]
    return reviewers


# ---------- risk ----------

LEVELS = ["low", "medium", "high"]


def risk(stats, gates, profile):
    """Rules only. The orchestrator may raise the result, never lower it."""
    files = [s[0] for s in stats]
    lines = sum(s[1] + s[2] for s in stats)
    level, reasons = 0, []

    def bump(to, why):
        nonlocal level
        level = max(level, LEVELS.index(to))
        reasons.append(f"{to}: {why}")

    mig = [f for f in files if matches(f, path_patterns(profile, "migrations"))]
    if mig:
        bump("high", f"migration/schema files changed: {', '.join(mig[:5])}")
    if lines > 1000:
        bump("high", f"{lines} lines changed (>1000)")
    elif lines > 400:
        bump("medium", f"{lines} lines changed (>400)")
    if len(files) > 15:
        bump("medium", f"{len(files)} files changed (>15)")
    sens = [f for f in files if matches(f, path_patterns(profile, "sensitive"))]
    if sens:
        bump("medium", f"sensitive paths: {', '.join(sens[:5])}")
    deps = [f for f in files if matches(f, path_patterns(profile, "dependencies"))]
    if deps:
        bump("medium", f"dependency manifests: {', '.join(deps[:5])}")
    for g in gates.get("gates", []):
        if g["kind"] in ("secrets", "sast") and g["status"] != "pass":
            bump("medium", f"security gate '{g['name']}' {g['status']}")
    if not reasons:
        reasons.append("low: no rule triggered")
    return {"level": LEVELS[level], "reasons": reasons, "lines": lines, "files": len(files)}


# ---------- gates ----------

def scan_secrets(worktree, files):
    hits = []
    for f in files:
        p = Path(worktree) / f
        if not p.is_file() or p.stat().st_size > 1_000_000:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if any(rx.search(line) for rx in SECRET_PATTERNS):
                hits.append(f"{f}:{n}")
    return hits


def detect_commands(worktree):
    w = Path(worktree)
    if any(w.glob("*.sln")) or any(w.glob("*.slnx")) or any(w.rglob("*.csproj")):
        return {"build": "dotnet build", "test": "dotnet test --no-build"}
    if (w / "package.json").exists():
        return {"build": "npm run build --if-present", "test": "npm test"}
    if (w / "pyproject.toml").exists() or any(w.rglob("test_*.py")):
        return {"test": "python -m pytest -q"}
    if (w / "go.mod").exists():
        return {"build": "go build ./...", "test": "go test ./..."}
    return {}


def run_cmd(cmd, cwd, timeout=1800):
    try:
        r = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, (r.stdout + r.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"


def gates(worktree, base, profile):
    results = []
    commands = profile.get("commands") or detect_commands(worktree)
    source = "profile" if profile.get("commands") else "detected"
    if not commands:
        results.append({"name": "build/test", "kind": "build", "status": "fail",
                        "log": "no commands in profile and stack not detected"})
    for name in ("build", "lint", "test"):
        if name in commands:
            code, log = run_cmd(commands[name], worktree)
            results.append({"name": name, "kind": "build", "command": commands[name], "source": source,
                            "status": "pass" if code == 0 else "fail", "log": log})

    if shutil.which("gitleaks"):
        code, log = run_cmd(f"gitleaks detect --no-banner --source . --log-opts={base}..HEAD", worktree)
        results.append({"name": "gitleaks", "kind": "secrets", "status": "pass" if code == 0 else "fail", "log": log})
    else:
        files = [s[0] for s in diff_stats(worktree, base)]
        hits = scan_secrets(worktree, files)
        results.append({"name": "secret-regex", "kind": "secrets", "status": "fail" if hits else "pass",
                        "log": "\n".join(hits) or "no matches (gitleaks not installed; regex fallback)"})

    if shutil.which("semgrep"):
        code, log = run_cmd("semgrep scan --config auto --error --quiet", worktree)
        results.append({"name": "semgrep", "kind": "sast", "status": "pass" if code == 0 else "fail", "log": log})
    else:
        results.append({"name": "semgrep", "kind": "sast", "status": "skipped", "log": "semgrep not installed"})

    passed = all(g["status"] != "fail" for g in results)
    return {"passed": passed, "gates": results}


# ---------- cli ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["gates", "route", "risk"])
    ap.add_argument("worktree")
    ap.add_argument("--base", required=True, help="base branch/ref the work branched from")
    ap.add_argument("--profile", help="default: <worktree>/.factory/profile.md")
    ap.add_argument("--gates", help="gates JSON file (risk only)")
    ap.add_argument("--out", help="also write JSON here")
    a = ap.parse_args(argv)

    profile = load_profile(a.profile or Path(a.worktree) / ".factory" / "profile.md")
    if a.command == "gates":
        result = gates(a.worktree, a.base, profile)
    elif a.command == "route":
        files = [s[0] for s in diff_stats(a.worktree, a.base)]
        result = {"reviewers": route(files, profile), "files": files}
    else:
        g = json.loads(Path(a.gates).read_text(encoding="utf-8")) if a.gates else {}
        result = risk(diff_stats(a.worktree, a.base), g, profile)

    text = json.dumps(result, indent=2)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    print(text)
    return 1 if a.command == "gates" and not result["passed"] else 0


if __name__ == "__main__":
    sys.exit(main())
