"""Repeatable defensive checks. Run from repo root with python qa/security.py.

Install server/requirements.txt first, then pip-audit, detect-secrets, bandit
and ruff. Only package names and versions go to PyPI. Never verify possible
credentials remotely. Report locations and rule names without matching text.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import distribution, version
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
issues = []


def run(*args, timeout=60, **kwargs):
    return subprocess.run(args, text=True, cwd=ROOT, capture_output=True, timeout=timeout, **kwargs)


def fail(reason):
    issues.append(reason)
    print("REVIEW", reason)


def closure():
    """Resolve the installed, platform-specific transitive closure, including test dependencies."""
    pending = [(Requirement(line), "") for line in Path("server/requirements.txt").read_text().splitlines()
               if line.strip() and not line.lstrip().startswith("#")]
    versions = {}
    seen = set()
    while pending:
        req, extra = pending.pop()
        if req.marker and not req.marker.evaluate({"extra": extra}):
            continue
        key = canonicalize_name(req.name)
        dist = distribution(key)
        if dist.version not in req.specifier:
            fail(f"unsatisfied dependency {req} with {dist.version}")
        versions[key] = dist.version
        for feature in req.extras | {""}:
            if (key, feature) not in seen:
                seen.add((key, feature))
                pending.extend((Requirement(item), feature) for item in dist.requires or [])
    return dict(sorted(versions.items()))


def dependencies():
    versions = closure()
    print("server/requirements.txt, installed closure including pytest:", len(versions))
    pins = "".join(f"{k}=={v}\n" for k, v in versions.items())
    print(pins, end="")
    check = run(PY, "-m", "pip", "check")
    print("python -m pip check (whole environment) exit", check.returncode)
    if check.returncode:
        fail("inspect installed package conflicts locally")
    env = os.environ.copy()
    # Honor the same transport and CA bundle as the package installer.
    if env.get("PIP_PROXY"):
        env["HTTPS_PROXY"] = env["https_proxy"] = env["PIP_PROXY"]
    if env.get("PIP_CERT"):
        env["REQUESTS_CA_BUNDLE"] = env["PIP_CERT"]
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / "closure.txt"
        target.write_text(pins, encoding="utf-8")
        options = "-m pip_audit -s pypi --strict --disable-pip --no-deps --timeout 10 -f json --progress-spinner off -r"
        # --no-deps skips re-resolution only. Every member is explicitly pinned above.
        print("python", options, "<closure.txt>")
        report = run(PY, *options.split(), str(target), timeout=180, env=env)
        if not report.stdout.strip():
            fail("pip-audit returned no JSON. Check PyPI connectivity and TLS trust.")
            return
        packages = json.loads(report.stdout)["dependencies"]
        verified = {canonicalize_name(p["name"]): p.get("version") for p in packages if "skip_reason" not in p}
        findings = [(p["name"], advisory["id"], advisory["fix_versions"]) for p in packages
                    for advisory in p.get("vulns", [])]
        print("pip-audit exit", report.returncode, "audited", len(verified), "reported advisories", len(findings))
        for finding in findings:
            print(*finding)
        if verified != versions or findings or report.returncode:
            fail("Dependency audit incomplete or reported advisories")


def static():
    report = run(PY, "-m", "bandit", "-r", "server/app", "-f", "json")
    data = json.loads(report.stdout)
    print("bandit -r server/app -f json exit", report.returncode, "lines", data["metrics"]["_totals"]["loc"],
          "issues", len(data["results"]), "errors", len(data["errors"]))
    for row in data["results"]:
        print(row["filename"], row["line_number"], row["test_id"], row["issue_severity"])
    if report.returncode or data["errors"]:
        fail("Bandit")
    lint = run("ruff", "check", "server/app", "--no-cache", "--select", "S", "--output-format", "json")
    print("ruff check server/app --no-cache --select S exit", lint.returncode)
    for row in json.loads(lint.stdout):
        print(Path(row["filename"]).relative_to(ROOT), row["location"]["row"], row["code"])
    if lint.returncode:
        fail("Ruff security checks")


def documented_digest(path, line):
    """Recognize pinned revisions and SHA256 manifests by exact document shape."""
    if path == "evaluation/run.py":
        return bool(re.fullmatch(r"BASE = '[0-9a-f]{40}'", line))
    if path == "evaluation/results.json":
        return bool(re.fullmatch(
            r'\s*"(?:head|baseline)": "[a-f0-9]{40}",?|\s*"(?:server|evaluation|public)/[^"]+": "[a-f0-9]{64}",?', line))
    return False


def secrets(files):
    files = [name for name in files if name != "docs/security-results.txt"]
    result = run(PY, "-m", "detect_secrets", "scan", "--no-verify", "--all-files", *files)
    if result.returncode:
        fail("Secret detector execution failed")
        return
    report = json.loads(result.stdout)
    explained = Counter()
    print("detect-secrets scan --no-verify --all-files <Git working files>", len(files),
          "paths,", len(report["plugins_used"]), "plugins, exit", result.returncode)
    for path, rows in report["results"].items():
        source = Path(path).read_text(encoding="utf-8").splitlines()
        for row in rows:
            n = row["line_number"]
            if row["type"] == "Hex High Entropy String" and documented_digest(path, source[n - 1]):
                explained[path] += 1
            else:
                fail(f"{path}:{n} {row['type']}")
    print("Recognized revision IDs and evaluation digest fields", dict(explained))
    print("Scope: Git tracked and nonignored untracked working files, excluding this report.")
    print("Default plugin filters apply. Binary media, prior Git history and local ignored state are outside scope.")


def exposure(files):
    manifest = hashlib.sha256()
    public = [x for x in files if x.startswith("public/")]
    print("Public artifact files", len(public))
    for name in sorted(public):
        path = Path(name)
        if path.is_symlink():
            fail(f"Symlink in public tree {name}")
            continue
        raw = path.read_bytes()
        manifest.update(name.encode() + b"\0" + hashlib.sha256(raw).digest())
        if path.suffix.lower() in {".png", ".jpg", ".mp4", ".webm", ".webp"}:
            continue
        text = raw.decode("utf-8").replace("http://www.w3.org/2000/svg", "")
        for label, pattern in (
            ("absolute remote resource", r"https?://|(?:href|src)=[\"']//"),
            ("external communication primitive", r"sendBeacon|WebSocket|XMLHttpRequest|EventSource|postMessage\("),
            ("dynamic script primitive", r"\beval\s*\(|new\s+Function\s*\(|document\.write\s*\("),
            ("credential or persistent cookie", r"EDIS_PROVIDER_|Authorization:\s*Bearer|document\.cookie"),
            ("email address", r"\b[\w.+-]+@[\w.-]+\.\w+"),
        ):
            if re.search(pattern, text, re.I):
                fail(f"{name} contains {label}")
        for token in ("fetch(", "sessionStorage", "localStorage", "innerHTML"):
            hits = [str(i) for i, line in enumerate(text.splitlines(), 1) if token in line]
            if hits:
                print("Review surface", name, token, ",".join(hits))
    print("Static artifact digest SHA256", manifest.hexdigest())
    markup = Path("public/index.html").read_text()
    for directive in ("default-src 'none'", "script-src 'self'", "connect-src 'self'", "form-action 'none'"):
        if directive not in markup:
            fail("CSP check " + directive)
    contacts = [s for p in Path("server/app/data/cases").glob("*.json")
                for s in re.findall(r"@[a-zA-Z0-9.-]+", p.read_text())]
    print("Fictional legacy email domains", sorted(set(contacts)))
    if any(x != "@example.com" and not x.endswith(".example") for x in contacts):
        fail("Check legacy fixture addresses")
    print("Static source checks cannot establish privacy, prevent all injection or prove absence of vulnerabilities.")


if __name__ == "__main__":
    os.chdir(ROOT)
    print("python qa/security.py", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print(platform.system(), platform.machine(), platform.python_version())
    print("HEAD", run("git", "rev-parse", "HEAD").stdout.strip())
    print({tool: version(tool) for tool in ("bandit", "ruff", "detect-secrets", "pip-audit", "packaging")})
    listing = run("git", "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    listing.check_returncode()
    files = [s for s in listing.stdout.split("\0") if s and Path(s).is_file()]
    for step in (static, lambda: secrets(files), lambda: exposure(files), dependencies):
        try:
            step()
        except Exception as exc:
            fail(f"{step.__name__} could not complete ({type(exc).__name__})")
    print("Review items", len(issues))
    sys.exit(bool(issues))
