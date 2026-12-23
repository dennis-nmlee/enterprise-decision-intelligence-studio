"""Shared fixtures: fresh store per test, in tmp runtime dir."""
import sys
from pathlib import Path

import pytest

SERVER_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SERVER_DIR))


@pytest.fixture()
def fresh_store(tmp_path, monkeypatch):
    monkeypatch.setenv("EDIS_RUNTIME_DIR", str(tmp_path / "runtime"))
    monkeypatch.setenv("EDIS_SEED_DEMO", "true")
    monkeypatch.setenv("EDIS_MODE", "offline")
    import importlib
    from app.core import config
    importlib.reload(config)
    from app import store as store_mod
    importlib.reload(store_mod)
    return store_mod.store


@pytest.fixture()
def complex_case(fresh_store):
    return fresh_store.get_case("CLM-2026-0417")


@pytest.fixture()
def simple_case(fresh_store):
    return fresh_store.get_case("CLM-2026-0412")


@pytest.fixture()
def complaint_case(fresh_store):
    return fresh_store.get_case("CMP-2026-0231")


@pytest.fixture()
def analysis_of(fresh_store):
    from app.agents.orchestrator import run_analysis
    from app.providers.simulated import SimulatedProvider
    from app.engine.dashboard import load_ops

    def _run(case_id):
        case = fresh_store.get_case(case_id)
        rules = fresh_store.get_rules(case.scenario)
        return run_analysis(case, rules, load_ops(), SimulatedProvider())
    return _run
