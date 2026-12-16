"""Self-check for factory.py. Run: python test_factory.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import factory as f  # noqa: E402

PROFILE = """# Project profile
## Stack
- language: C#
## Commands
- build: `dotnet build`
- test: dotnet test --no-build
## Paths
- frontend: src/Web/ClientApp/*
- sensitive: src/Identity/*
- migrations: db/changes/*
"""


def test_parse_profile():
    p = f.parse_profile(PROFILE)
    assert p["commands"] == {"build": "dotnet build", "test": "dotnet test --no-build"}, p["commands"]
    assert p["paths"]["frontend"] == "src/Web/ClientApp/*"
    assert p["stack"]["language"] == "C#"


def test_route():
    p = f.parse_profile(PROFILE)
    assert f.route(["src/Api/OrdersController.cs"], p) == ["code-reviewer"]
    assert f.route(["src/Web/ClientApp/main.ts"], p) == ["code-reviewer", "ux-reviewer", "ui-reviewer"]
    assert f.route(["src/Web/Pages/Index.cshtml"], p) == ["code-reviewer", "ux-reviewer", "ui-reviewer"]
    assert "security-reviewer" in f.route(["src/Identity/Login.cs"], p)       # profile sensitive
    assert "security-reviewer" in f.route(["src/Api/AuthHandler.cs"], p)      # default sensitive
    assert "security-reviewer" in f.route(["src/Api/Api.csproj"], p)          # dependency manifest


def test_risk():
    p = f.parse_profile(PROFILE)
    ok = {"gates": [{"name": "gitleaks", "kind": "secrets", "status": "pass"},
                    {"name": "semgrep", "kind": "sast", "status": "pass"}]}
    assert f.risk([("src/Api/A.cs", 10, 2)], ok, p)["level"] == "low"
    skipped = {"gates": [{"name": "semgrep", "kind": "sast", "status": "skipped"}]}
    assert f.risk([("src/Api/A.cs", 10, 2)], skipped, p)["level"] == "medium"
    assert f.risk([("db/changes/001_add.sql", 5, 0)], ok, p)["level"] == "high"
    assert f.risk([("src/Infrastructure/Migrations/2026_Init.cs", 5, 0)], ok, p)["level"] == "high"
    assert f.risk([("src/Api/A.cs", 300, 200)], ok, p)["level"] == "medium"
    assert f.risk([("src/Api/A.cs", 900, 200)], ok, p)["level"] == "high"


def test_secret_regex():
    bad = ['key = "-----BEGIN RSA PRIVATE KEY-----"', "aws = AKIAABCDEFGHIJKLMNOP",
           'password: "hunter2hunter2"', "Server=x;Password=Sup3rSecret;", "token = ghp_" + "a" * 36]
    good = ['password = os.environ["DB_PASSWORD"]', 'var label = "Password";', "api_key = config.key"]
    for line in bad:
        assert any(rx.search(line) for rx in f.SECRET_PATTERNS), line
    for line in good:
        assert not any(rx.search(line) for rx in f.SECRET_PATTERNS), line


def test_end_to_end_on_git_repo():
    """gates/route/risk against a real throwaway repo: passing test, then a planted secret."""
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(a, cwd=d, check=True, capture_output=True)  # noqa: E731
        run("git", "init", "-q", "-b", "main")
        run("git", "config", "user.email", "t@t")
        run("git", "config", "user.name", "t")
        Path(d, ".factory").mkdir()
        Path(d, ".factory", "profile.md").write_text(
            f"## Commands\n- test: {sys.executable} -c \"print('ok')\"\n", encoding="utf-8")
        Path(d, "README.md").write_text("x\n")
        run("git", "add", ".")
        run("git", "commit", "-q", "-m", "init")
        run("git", "checkout", "-q", "-b", "factory/T-1")
        Path(d, "app.py").write_text("def add(a, b):\n    return a + b\n")
        Path(d, "docs", "adlc", "T-1").mkdir(parents=True)
        Path(d, "docs", "adlc", "T-1", "spec.md").write_text("# trail, not product code\n")
        run("git", "add", ".")
        run("git", "commit", "-q", "-m", "feat")

        prof = f.load_profile(Path(d, ".factory", "profile.md"))
        g = f.gates(d, "main", prof)
        assert g["passed"], json.dumps(g, indent=1)
        assert {x["name"]: x["status"] for x in g["gates"]}["test"] == "pass"
        assert f.route(["app.py"], prof) == ["code-reviewer"]
        assert [s[0] for s in f.diff_stats(d, "main")] == ["app.py"]

        Path(d, "settings.py").write_text('API_KEY = "abcd1234efgh5678"\n')
        run("git", "add", ".")
        run("git", "commit", "-q", "-m", "oops")
        g = f.gates(d, "main", prof)
        secrets = [x for x in g["gates"] if x["kind"] == "secrets"][0]
        if secrets["name"] == "secret-regex":
            assert not g["passed"] and "settings.py:1" in secrets["log"], secrets


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} passed")
