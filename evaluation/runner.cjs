/* No DOM or network. This is the exact script served by the static site. */
'use strict';
const fs = require('node:fs');
const {performance} = require('node:perf_hooks');
const tests = JSON.parse(fs.readFileSync(0, 'utf8'));
const t0 = performance.now();
require('../public/engine.js');
const load_ms = performance.now() - t0;
function run(input) {
  try {
    return {out: globalThis.Studio.analyze(input)};
  } catch (e) {
    return {error: e.message};
  }
}
const baseline = process.memoryUsage().heapUsed;
let peak = baseline;
const rows = tests.map((input) => {
  const before = JSON.stringify(input);
  const first = run(input);
  const fingerprint = JSON.stringify(first);
  const timings = [];
  let stable = true;
  for (let i=0; i<30; i++) {
    const t = performance.now();
    const result = run(input);
    timings.push(performance.now() - t);
    if (JSON.stringify(result) !== fingerprint) stable = false;
    peak = Math.max(peak,process.memoryUsage().heapUsed);
  }
  return {answer:first, stable, unchanged:before===JSON.stringify(input), timings};
});
process.stdout.write(JSON.stringify({version:process.version, load_ms,
  sampled_heap_growth_bytes:peak-baseline, rows}));
