#!/usr/bin/env python3
"""Acceptance, parity, reference and resource checks. See README.md."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc

from cases import DEV, HELD

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = '6057ff179f56e8568a41a67b6b633536ed880575'
sys.path.insert(0, str(ROOT / 'server'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def serialize(x):
    return json.dumps(x, allow_nan=False, sort_keys=True, ensure_ascii=False)


def command(args, data, **kwargs):
    p = subprocess.run(args, cwd=ROOT, text=True, encoding='utf-8', input=serialize(data),
                       stdout=subprocess.PIPE, check=True, timeout=90, **kwargs)
    return json.loads(p.stdout)


def summary(samples):
    return dict(n=len(samples), median_ms=round(statistics.median(samples), 5),
                p95_ms=round(sorted(samples)[math.ceil(0.95*len(samples))-1], 5))


def check(row, answer):
    """Check gold labels, source slices and trace consistency without calling a parser."""
    if 'error' in row:
        return [] if answer == {'error': row['error']} else ['expected '+row['error']]
    if 'error' in answer:
        return [answer['error']]
    result = answer['out']
    gold = row['expect']
    issues = []
    for key in ['decision', 'amount', 'variance']:
        if result[key] != gold[key]:
            issues.append(f"{key} expected {gold[key]} got {result[key]}")
    for key in ['conflicts', 'missing', 'unknown', 'quarantine']:
        if sorted(result[key]) != sorted(gold[key]):
            issues.append(f"{key} expected {gold[key]} got {result[key]}")
    docs = {d['id']: d for d in row['input']['documents']}
    if sorted(docs, key=lambda k: docs[k]['date']) != result['timeline']:
        issues.append('timeline order')
    found = []
    for f in result['facts']:
        doc = f['doc']
        start, end = f['start'], f['end']
        if (doc not in docs or doc in gold['quarantine'] or
            not 0 <= start < end <= len(docs[doc]['text']) or
                docs[doc]['text'][start:end] != f['source']):
            issues.append('provenance '+f['id'])
        found.append([doc, f['kind'], f['fen']])
    if sorted(found) != sorted(gold['facts']):
        issues.append(f"facts expected {gold['facts']} got {found}")
    trace = result['trace']
    tools = [step['tool'] for step in trace]
    budget = ['screen', 'extract', 'verify', 'reconcile', 'calculate', 'route']
    if trace[1]['output']['unresolved']:
        budget.insert(2, 'retry')
    if (tools != budget or trace[-1]['output']['decision'] != result['decision']
            or trace[-2]['output']['amount'] != result['amount']
            or trace[-3]['output']['inputs'] != result['inputs']
            or any(not isinstance(t[k], dict) for t in trace for k in ['input', 'output'])):
        issues.append('trace contract')
    return issues


def python_run(inputs):
    t = time.perf_counter_ns()
    from app.engine.studio import analyze
    load_ms = (time.perf_counter_ns() - t) / 1e6

    def run(x):
        try:
            return {'out': analyze(x)}
        except ValueError as exc:
            return {'error': str(exc)}

    rows = []
    for item in deepcopy(inputs):
        before = serialize(item)
        answer = run(item)
        first = serialize(answer)
        stable = True
        timings = []
        for _ in range(30):
            t = time.perf_counter_ns()
            result = run(item)
            timings.append((time.perf_counter_ns() - t)/1e6)
            if serialize(result) != first:
                stable = False
        rows.append(dict(answer=answer, timings=timings, stable=stable, unchanged=serialize(item)==before))
    tracemalloc.start()
    for item in inputs:
        run(item)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return dict(rows=rows, load_ms=load_ms, traced_peak_bytes=peak, version=platform.python_version())


def browser_run(inputs):
    """Load only the shipped engine, in a blank browser context with transport disabled."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),
            args=['--enable-precise-memory-info'], headless=True)
        page = browser.new_page()
        page.context.set_offline(True)
        requests = []
        page.on('request', lambda _: requests.append(1))
        page.add_script_tag(path=str(ROOT / 'public/engine.js'))
        measurements = page.evaluate("""items => {
          const baseline = performance.memory.usedJSHeapSize;
          let peak = baseline;
          const rows = items.map(x => {
            const run = () => {
                try {return {out: Studio.analyze(x)}}
                catch(error) {return {error: error.message}}
            }
            const before = JSON.stringify(x), answer = run(), timings = [];
            let stable = true;
            for(let i=0;i<30;i++){
                const start = performance.now(), current = run();
                timings.push(performance.now()-start);
                if(JSON.stringify(answer)!==JSON.stringify(current)) stable=false;
                peak = Math.max(peak,performance.memory.usedJSHeapSize);
            }
            return {answer, timings, stable, unchanged:before===JSON.stringify(x)};
          });
          // Short calls fall below timer resolution. Time a second, uninstrumented batch.
          const valid = items.filter((_,i) => rows[i].answer.out);
          const start = performance.now();
          for(let i=0;i<100;i++){
            for(const item of valid) Studio.analyze(item);
          }
          const batch_ms = performance.now()-start;
          return {rows, sampled_heap_growth_bytes:peak-baseline, batch_calls:valid.length*100, batch_ms};
        }""", inputs)
        version = browser.version
        browser.close()
    measurements['batch_ms'] = round(measurements['batch_ms'], 3)
    measurements['batch_mean_ms'] = round(measurements['batch_ms']/measurements['batch_calls'], 5)
    return dict(**measurements, version=version, engine_request_events=len(requests))


def probe(baseline, rows):
    """Read the pinned ancestor into an isolated temporary tree. Never use the working v1 files."""
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        base = ROOT
        if baseline:
            base = temp
            archive = str(temp / 'ancestor.tar')
            subprocess.run(['git', 'archive', '-o', archive, BASE, 'server', 'web'], cwd=ROOT, check=True)
            shutil.unpack_archive(archive, directory)
        env = {k: v for k, v in os.environ.items() if not k.startswith("EDIS_")}
        env.update(PYTHONPATH=str(base/'server'), EDIS_MODE='offline',
                   EDIS_RUNTIME_DIR=str(temp/'run'), PYTHONDONTWRITEBYTECODE='1')
        return command([sys.executable, str(HERE/'reference.py')], rows, env=env)


def evaluate(tests, browser):
    inputs = [row['input'] for row in tests]
    engines = dict(node=command(['node', str(HERE/'runner.cjs')], inputs), python=python_run(inputs))
    if browser:
        engines['chromium'] = browser_run(inputs)
    rows = {}
    totals = Counter()
    for i, row in enumerate(tests):
        samples = {name: data['rows'][i] for name, data in engines.items()}
        answer = samples['python']['answer']
        issues = check(row, answer)
        for name, sample in samples.items():
            if not sample['stable']:
                issues.append(name+' output changed')
            if not sample['unchanged']:
                issues.append(name+' input changed')
            if serialize(sample['answer']) != serialize(answer):
                issues.append(name+' parity')
        accepted = 'out' in answer
        outcome = answer['out']['decision'] if accepted else answer['error']
        totals[outcome] += 1
        item = dict(outcome=outcome, issues=issues)
        if accepted:
            result = answer['out']
            item.update(amount=result['amount'], variance=result['variance'], spans=len(result['facts']),
                        retry=any(t['tool']=='retry' for t in result['trace']))
        if row['input'].get('scenario') == 'motor' and accepted:
            item['python_median_ms'] = summary(samples['python']['timings'])['median_ms']
        rows[row['id']] = item
    summary_by_engine = {}
    for name, data in engines.items():
        vals = data.pop('rows')
        latency = summary([t for r in vals if 'out' in r['answer'] for t in r['timings']])
        summary_by_engine[name] = dict(**data, valid_calls=latency)
    return dict(n=len(tests), passed=sum(not v['issues'] for v in rows.values()),
                spans=sum(v.get('spans', 0) for v in rows.values()),
                retries=sum(v.get('retry', 0) for v in rows.values()),
                outcomes=dict(totals), engines=summary_by_engine, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true')
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--dev', action='store_true', help='development only, no baseline required')
    parser.add_argument('--save', type=Path, help='write full JSON to this path')
    args = parser.parse_args()
    files = [ROOT/'public/engine.js', *sorted((ROOT/'server/app').rglob('*.py')),
             *sorted((ROOT/'server/app/data').rglob('*.json')), *sorted(HERE.glob('*.py')), HERE/'runner.cjs']
    report = dict(head=git('rev-parse', 'HEAD'), baseline=BASE if args.baseline else None,
                  dirty=bool(git('status', '--porcelain')),
                  command='python evaluation/run.py '+' '.join(sys.argv[1:]),
                  sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
                  platform=platform.system()+' '+platform.machine(),
                  dependencies={p:metadata.version(p) for p in ['fastapi','pydantic','httpx'] +
                                (['playwright'] if args.browser else [])})
    sets = [('development', DEV)]
    if not args.dev:
        sets.append(('held', HELD))
    failures = []
    for key, tests in sets:
        data = report[key] = evaluate(tests, args.browser)
        print(key, f"{data['passed']}/{data['n']}", f"{data['spans']} spans, {data['retries']} retries")
        print(json.dumps(data['engines'], indent=2))
        for uid, item in data['rows'].items():
            if item['issues']:
                failures.append(uid)
                print(uid, item['issues'])
        if args.browser and data['engines']['chromium']['engine_request_events']:
            failures.append('unexpected network activity')
    if not args.dev:
        current = report['provider'] = probe(False, [])['provider']
        print('current API', current)
        for fault, row in current.items():
            if row != dict(http=200, attempts=1, fallback=True, mode='offline_simulated',
                           payout=3800, action='approve_payout'):
                failures.append('provider '+fault)
        if args.baseline:
            comparison = [row for row in HELD if row['input']['scenario']=='motor' and 'expect' in row]
            original = report['original'] = probe(True, comparison)
            for test in comparison:
                result = original['motor'][test['id']]
                result['gold_amount'] = test['expect']['amount']
                result['amount_matches'] = result['amount'] == result['gold_amount']
            print('original API', original['provider'])
            print('original motor amount matches', sum(r['amount_matches'] for r in original['motor'].values()),
                  '/', len(comparison))
    report['failures'] = failures
    if args.save:
        args.save.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print('Failed checks:', failures)
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
