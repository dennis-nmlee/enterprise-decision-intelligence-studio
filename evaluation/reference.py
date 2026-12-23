"""Subprocess probe. PYTHONPATH selects the API revision in an isolated runtime."""
import json
import statistics
import sys
import time
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app import main
from app.agents.orchestrator import run_analysis
from app.core.models import Bilingual, Case, Document
from app.engine.dashboard import load_ops
from app.providers.openai_compat import OpenAICompatProvider
from app.providers.simulated import SimulatedProvider


def outage(fault):
    """Replace the provider entirely at the I/O boundary. No real request is constructed."""
    with TestClient(main.app, raise_server_exceptions=False) as client:
        cid = '/api/cases/CLM-2026-0412'
        provider = OpenAICompatProvider("https://unreachable.invalid", "", "fixture")
        effect = httpx.ReadTimeout("synthetic outage") if fault == "timeout" else ConnectionError("synthetic outage")
        with patch.object(main, 'get_provider', return_value=provider), \
             patch.object(OpenAICompatProvider, 'complete', side_effect=effect) as mocked:
            resp = client.post(cid + '/analyze', json={})
            answer = {'http': resp.status_code, 'attempts': mocked.call_count}
            # Never use a stale result after a failed request.
            if resp.status_code == 200:
                record = client.get(cid + '/analysis').json()
                answer['mode'] = record['provider_mode']
                answer["fallback"] = record.get("provider_fallback", False)
                answer['payout'] = record['decision']['payout']
                answer['action'] = record['decision']['action']
            return answer


def baseline(rows):
    """Time identical document text and rules through the original motor analysis."""
    provider = SimulatedProvider()
    ops = load_ops()
    report = {}
    for row in rows:
        data = row['input']
        template = main.store.get_rules("motor_insurance")
        rules = json.loads(json.dumps(template))
        for key in ('limit', 'deductible'):
            if key in data['rules']:
                rules['coverage'][key] = data['rules'][key]
        if 'reviewLimit' in data['rules']:
            rules['thresholds']['auto_approve_max'] = data['rules']['reviewLimit']
        case = Case(id=row['id'], scenario='motor_insurance', opened_at='2026-12-01T08:00:00',
                    summary=Bilingual(en='Synthetic benchmark'),
                    documents=[Document(id=d['id'], kind='note', filename=d['id']+'.txt',
                                        title=Bilingual(en=d['title']), received_at=d['date']+'T08:00:00',
                                        content=d['text']) for d in data['documents']])
        times = []
        for i in range(31):
            start = time.perf_counter_ns()
            result = run_analysis(case, rules, ops, provider)
            if i:
                times.append((time.perf_counter_ns() - start) / 1e6)
        decision = result.decision
        report[row['id']] = dict(amount=round(decision.payout * 100),
                                 action=decision.action, human=decision.requires_human_approval,
                                 median_ms=round(statistics.median(times), 5))
    return report


if __name__ == "__main__":
    rows = json.load(sys.stdin)
    print(json.dumps(dict(motor=baseline(rows), provider={f: outage(f) for f in ['timeout', 'connection']})))
