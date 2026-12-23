"""Reproduce the original API journey against a checkout, using only local fixtures."""
import hashlib
import json
import os
import platform
import statistics
import sys
import tempfile
import time
import tracemalloc
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch


def replay(root):
    server = root / "server"
    sys.path.insert(0, str(server))
    files = sorted((server / "app").rglob("*.py")) + sorted((server / "app/data").rglob("*.json"))
    digest = hashlib.sha256()
    for path in files:
        if path.name != "studio.py":  # independent studio engine
            digest.update(str(path.relative_to(server)).encode() + b"\0" + path.read_bytes())
    print("Legacy Python + fixture SHA256", digest.hexdigest())
    print(platform.system(), platform.machine(), platform.python_version())
    print({k: version(k) for k in ("fastapi", "starlette", "pydantic", "httpx", "uvicorn", "pytest")})
    from fastapi.testclient import TestClient
    from app import main
    from app.agents.orchestrator import run_analysis
    from app.engine.dashboard import load_ops
    from app.providers.openai_compat import OpenAICompatProvider
    from app.providers.simulated import SimulatedProvider

    with TestClient(main.app, raise_server_exceptions=False) as client:
        print("SPA", client.get("/").status_code, "mode", client.get("/api/meta").json()["mode"])
        assert client.get("/api/ops").json()["assumptions_label"]["en"].startswith("SIMULATED")
        cases = client.get("/api/cases").json()
        assert len(cases) == 3
        for entry in cases:
            endpoint = "/api/cases/" + entry["id"]
            documents = client.get(endpoint + "/documents").json()
            assert len(documents) == entry["documents"]
            assert client.post(endpoint + "/analyze").status_code == 200
            data = client.get(endpoint + "/analysis").json()
            decision = data["decision"]
            quarantined = {q["doc_id"] for q in data["quarantine"]}
            print(entry["id"], "documents", len(documents), "facts", len(data["facts"]),
                  "events", len(data["timeline"]), "graph nodes", len(data["evidence_graph"]["nodes"]),
                  "action", decision["action"], "score", decision["fraud_score"], "CNY", decision["payout"],
                  "quarantined docs", len(quarantined),
                  "facts from quarantined docs", sum(f["doc_id"] in quarantined for f in data["facts"]))

        complex_path = "/api/cases/CLM-2026-0417"
        simple_path = "/api/cases/CLM-2026-0412"
        rule_path = "/api/rules/motor_insurance"
        approve = {"approver": "Fixture reviewer"}
        for alias in ({"approver": " "}, approve):
            print("approval", "named" if alias == approve else "blank",
                  client.post(complex_path + "/approve", json=alias).status_code)
        old = client.get(simple_path + "/analysis").json()["decision"]["payout"]
        rules = client.get(rule_path).json()
        rules["coverage"]["deductible"] = 4000
        assert client.put(rule_path, json={"payload": rules}).status_code == 200
        print("Approval after rule edit without rerunning", client.post(complex_path + "/approve", json=approve).status_code)
        assert client.post(simple_path + "/analyze").status_code == 200
        new = client.get(simple_path + "/analysis").json()["decision"]["payout"]
        print("Deductible 1000 -> 4000, CNY", old, "->", new)
        assert (old, new) == (3800, 800)
        assert client.post(rule_path + "/reset").status_code == 200
        provider = OpenAICompatProvider("https://service.invalid", "", "fixture")
        with patch.object(main, "get_provider", return_value=provider), \
                patch.object(provider, "complete", side_effect=TimeoutError("synthetic outage")):
            response = client.post(complex_path + "/analyze")
            print("Mock live timeout", response.status_code, json.dumps(response.json(), ensure_ascii=False))
        print("Audit verifies", client.get("/api/audit/verify").json()["chain_valid"])

    ops, offline = load_ops(), SimulatedProvider()
    cases = main.store.list_cases()

    def run(case):
        return run_analysis(case, main.store.get_rules(case.scenario), ops, offline)

    for case in cases:
        run(case)
    times = []
    for _ in range(30):
        for case in cases:
            start = time.perf_counter_ns()
            run(case)
            times.append((time.perf_counter_ns() - start) / 1e6)
    tracemalloc.start()
    for case in cases:
        run(case)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print("Offline run_analysis, 30 x 3 warm runs, median ms", round(statistics.median(times), 3),
          "p95 ms (nearest rank)", round(sorted(times)[85], 3),
          "separate three-case tracked peak bytes", peak)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        os.environ.update(EDIS_RUNTIME_DIR=directory, EDIS_MODE="offline", EDIS_SEED_DEMO="true")
        replay(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2])
