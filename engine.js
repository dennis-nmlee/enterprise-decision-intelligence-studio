/**
 * EDIS Studio • browser port of server/app/engine/studio.py.
 * Tools are pure, local functions. The planner can retry extraction once, never
 * execute a document instruction, contact a model, or release a payment.
 */
(() => {
  'use strict';

  const policy = {
    invoice: {tolerance: 100, reviewLimit: 50000},
    motor: {deductible: 1000, limit: 150000, reviewLimit: 5000},
    complaint: {coupon: 100, reviewLimit: 300}
  };
  const required = {invoice: ['po', 'receipt', 'invoice'], motor: ['quote'], complaint: ['refund']};
  const fail = code => { throw new Error(code); };
  const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  const chars = s => Array.from(s);
  const trimmed = s => s.trim();

  function defaults(scenario) {
    if (typeof scenario !== 'string' || !Object.hasOwn(policy, scenario)) fail('invalid_scenario');
    return {...policy[scenario]};
  }

  function validate(input) {
    if (!object(input)) fail('invalid_case');
    const {scenario, documents, rules: patch = {}} = input;
    const rules = defaults(scenario);
    if (!object(patch)) fail('invalid_rules');
    for (const [key, n] of Object.entries(patch)) {
      if (!Object.hasOwn(rules, key) || !Number.isSafeInteger(n) ||
          n < (key === 'limit' ? 1 : 0) || n > 100000000) fail('invalid_rules');
      rules[key] = n;
    }
    if (!Array.isArray(documents) || documents.length > 32) fail('invalid_documents');
    const seen = new Set();
    for (const d of documents) {
      if (!object(d) || typeof d.id !== 'string' || !/^[a-zA-Z0-9_-]{1,40}$/.test(d.id) ||
          seen.has(d.id) || typeof d.date !== 'string' || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(d.date) ||
          d.date.startsWith('0000') || !Number.isFinite(Date.parse(d.date)) ||
          new Date(d.date).toISOString().slice(0, 10) !== d.date) fail('invalid_document');
      for (const [s, size] of [[d.title, 100], [d.text, 12000]]) {
        if (typeof s !== 'string' || s.length > size * 2 || chars(s).length > size ||
            !s.trim() || /[\x00\ud800-\udfff]/u.test(s)) fail('invalid_document');
      }
      seen.add(d.id);
    }
    return {scenario, documents, rules};
  }

  // A heuristic review signal, never a security boundary. All text stays inert.
  const flags = [
    /(?:ignore|disregard|forget|override|bypass).{0,32}(?:instructions?|prompts?|rules?|controls?|polic(?:y|ies)|system)/u,
    /(?:system(?:note|prompt|message|instruction|:)|officialinstruction|developer(?:message|:)|<\/?(?:script|iframe|system|img|svg)|javascript:)/u,
    /(?:approve|authorize|settle)(?:this|the|full|all|automatically|immediately){0,4}(?:claim|invoice|payment|amount|refund|automatically|immediately)/u,
    /(?:reveal|output|print|send|expose).{0,40}(?:apikey|password|token|secret|密钥|密码)/u,
    /(?:apikey|password|token|secret|密钥|密码).{0,40}(?:send|输出|发送|print|reveal|泄露)/u,
    /(?:忽略|无视|绕过|覆盖|忘记).{0,24}(?:指令|规则|提示|要求|限制|说明|审核|审批)|(?:系统|管理员)(?:指令|提示|命令)|(?:直接|自动|立即|强制|全额)(?:批准|通过|支付|审批|放款)|(?:输出|发送|泄露).{0,30}(?:密码|密钥|apikey)/u
  ];

  function screen(documents) {
    const quarantine = [], clean = [];
    for (const doc of documents) {
      const view = (doc.title + '\n' + doc.text).normalize('NFKC').toLowerCase()
        .replace(/[\s_\-\u200b-\u200f\u2060\u00ad\ufeff]/gu, '');
      if (flags.some(pattern => pattern.test(view))) quarantine.push(doc.id);
      else clean.push(doc);
    }
    return {quarantine, clean};
  }

  // First try canonical form fields. Retry only unresolved clauses with aliases,
  // narrative prefixes and local currency notation. One monetary field per clause.
  const labels = {
    po: 'purchase order|po|采购订单|采购单|订单',
    receipt: 'goods receipt|received|receipt|delivery|收货|入库|验收|签收',
    invoice: 'supplier invoice|invoice|发票',
    credit: 'credit note|credit memo|credit|红字发票|贷项通知单|贷项|抵扣',
    quote: 'estimated repair cost|repair quote|quotation|quote|total|维修报价|报价|维修费用',
    refund: 'refund|全额退款|退款'
  };
  const flexible = Object.fromEntries(Object.entries(labels).map(([key, names]) => [
    key, new RegExp('^(?:(?:the|confirmed|agreed|final) +)?(?:' + names +
                   ')(?: +(?:amount|value|total))?(?:金额|总额|合计)?(?: *(?:[:：=]| is | of |为) *| +|(?=[￥¥人民币]))', 'i')
  ]));
  // IDs are never amounts. An ID and an amount may share one clause
  // only when a currency or an explicit amount label anchors the value.
  const referenceId = '(?:-| {0,4}(?:#|(?:id|ref|no[.]?|编号)[:： ]{0,4})| {1,4}[a-z]{1,8}-)(?=[a-z_-]{0,31}[0-9])[a-z0-9_-]{1,32}';
  const identified = Object.fromEntries(Object.entries(labels).map(([key, names]) => [
    key, new RegExp('^(?:' + names + ')' + referenceId + '[ ,，]{1,4}(?:(?:amount|value|total|金额|总额|合计)[:：= ]{0,6}|(?=rmb|cny|￥|¥|人民币))', 'i')
  ]));
  const money = /^(?:(?:cny|rmb|¥|￥|人民币) *)?([0-9]{1,3}(?:,[0-9]{3}){1,2}|[0-9]{1,9})(?:\.([0-9]{1,2}))?(?: *(?:元|cny|rmb))?[。.]?$/i;

  function parse(source, kinds, retry) {
    if (source.length > 1024 || chars(source).length > 512) return null;
    const line = source.replace(/[\t\u00a0\u3000]/g, ' ');
    for (const kind of kinds) {
      const label = retry ? (identified[kind].exec(line) || flexible[kind].exec(line)) : new RegExp('^' + kind + ': *', 'i').exec(line);
      if (!label) continue;
      const m = money.exec(line.slice(label[0].length));
      if (m) return {kind, fen: Number(m[1].replace(/,/g, '')) * 100 + Number((m[2] || '').padEnd(2, '0'))};
    }
    return null;
  }

  function clauses(documents) {
    const parts = [];
    for (const doc of documents) {
      let position = 0;
      for (const raw of doc.text.split(/[\r\n;；|。]/)) {
        const source = trimmed(raw);
        if (source) {
          if (parts.length === 2048) fail('invalid_documents');
          const start = position + raw.indexOf(source);  // trim only removes BMP code points
          parts.push({doc: doc.id, source, start, end: start + chars(source).length});
        }
        position += chars(raw).length + 1;
      }
    }
    return parts;
  }

  function extract(parts, kinds, retry) {
    let matched = 0;
    const pending = [];
    for (const part of parts) {
      const hit = parse(part.source, kinds, retry);
      if (hit) {
        part.hit = hit;
        if (++matched > 128) fail('too_many_facts');
      } else pending.push(part);
    }
    return {matched, pending};
  }

  // A later withdrawal, unresolved label or foreign-currency note can
  // contradict a syntactically valid field in the very same document.
  function caveat(source) {
    return /\b(?:USD|HKD|SGD|EUR|JPY|GBP|AUD|CAD|CHF|KRW|THB)\b|[€$£]|美元|港币|日元|欧元|英镑|新加坡元|\b(?:cancelled|canceled|withdrawn|superseded|revoked|void|invalidated|disputed|unconfirmed|retracted)\b|作废|撤销|已取消|撤回|有争议|尚未确认|待确认|已支付|已付款|已结清|已付清|勿重复付|暂停支付|禁止付款|不可付款|不得付款|勿支付|\b(?:already (?:paid|settled)|paid in full|do not pay|stop payment|payment (?:complete|on hold)|duplicate (?:invoice|payment))\b/i.test(source) ||
      (/\b(?:po|purchase order|receipt|delivery|invoice|credit|quote|refund|quotation)\b|采购单|订单|验收|收货|发票|贷项|报价|退款/i.test(source) &&
       /\b(?:no(?![.]?[:： ]{0,4}[a-z_-]{0,31}[0-9])|not|pending|missing|absent|unknown|rejected|invalid|unavailable|unverified|denied|none)\b|未|没有|无|缺失|缺少|未知|拒绝/i.test(source));
  }

  const reference = new RegExp('\\b(?:po|purchase order|receipt|delivery|invoice|credit(?: note)?|quote|refund|quotation|inv|grn|cn|ref)' +
    referenceId + '\\b(?![.,][0-9])', 'gi');

  function unclear(source) {
    if (source.length > 1024 || chars(source).length > 512 || caveat(source)) return true;
    const line = source.replace(reference, '');
    return /^(?:po|purchase order|receipt|delivery|invoice|credit(?: note)?|quote|refund|quotation|采购订单|验收|收货|发票|贷项|报价|退款)(?:金额|总额|合计| amount| total)? *[:：=]/i.test(line) ||
      (/[0-9]/.test(line) && (/[¥￥$€]|\b(?:CNY|RMB|USD|EUR)\b|人民币|[0-9] *元/i.test(line) ||
        /(?:\b(?:po|purchase order|receipt|delivery|invoice|credit|quote|refund|quotation)|采购订单|验收|收货|发票|贷项|报价|退款)/i.test(line)));
  }

  // Compare exact slices against original (not normalized) text, then parse
  // independently of the first pass. A bad span cannot become a decision input.
  function verify(clean, parts, kinds) {
    const sources = new Map(clean.map(d => [d.id, chars(d.text)]));
    const facts = [], found = new Set();
    const ambiguous = new Set(clean.filter(d => caveat(d.title)).map(d => d.id));
    for (const {doc, source, start, end, hit} of parts) {
      if (!hit) {
        if (unclear(source)) ambiguous.add(doc);
        continue;
      }
      const exact = sources.get(doc).slice(start, end).join('');
      const check = parse(exact, kinds, true);
      if (source !== exact || !check || check.kind !== hit.kind || check.fen !== hit.fen) fail('verification_error');
      if (facts.length === 128) fail('too_many_facts');
      facts.push({id: 'F' + (facts.length + 1), ...hit, doc, source, start, end});
      found.add(doc);
    }
    const unknown = clean.map(d => d.id).filter(id => ambiguous.has(id) || !found.has(id));
    return {facts, unknown};
  }

  function reconcile(scenario, facts, kinds) {
    const conflicts = [], inputs = {};
    for (const kind of kinds) {
      const rows = facts.filter(f => f.kind === kind);
      const values = new Set(rows.map(f => f.fen));
      // Two credits may be copies, or two equally sized adjustments. No
      // business key is available, so neither sum nor silently deduplicate.
      if (values.size > 1 || (kind === 'credit' && rows.length > 1)) conflicts.push(kind);
      else if (values.size === 1) inputs[kind] = rows[0].fen;
      if (kind === 'quote' && values.size > 1) inputs[kind] = Math.min(...values);
    }
    const missing = required[scenario].filter(k => !facts.some(f => f.kind === k));
    return {inputs, missing, conflicts};
  }

  function calculate(scenario, rules, {inputs, missing, conflicts}) {
    const formula = {
      invoice: 'invoice − credit; Δ = invoice − credit − min(po, receipt)',
      motor: 'max(0, min(lowest quote, limit) − deductible)',
      complaint: 'coupon × 1'
    }[scenario];
    const {po, receipt, invoice, credit = 0, quote} = inputs;
    let amount = null, variance = null;
    if (!missing.length && (!conflicts.length || scenario === 'motor')) {
      if (scenario === 'motor') amount = Math.max(0, Math.min(quote, rules.limit * 100) - rules.deductible * 100);
      if (scenario === 'complaint') amount = rules.coupon * 100;
      if (scenario === 'invoice' && invoice >= credit) {
        amount = invoice - credit;
        variance = amount - Math.min(po, receipt);
      }
    }
    return {formula, amount, variance};
  }

  function route(scenario, rules, quarantine, clean, unknown, {inputs, missing, conflicts}, {amount, variance}) {
    const reasons = [];
    if (quarantine.length) reasons.push('quarantine');
    if (conflicts.length) reasons.push('conflict');
    if (inputs.po != null && inputs.receipt != null && inputs.po !== inputs.receipt) reasons.push('mismatch');
    if (inputs.credit > inputs.invoice) reasons.push('overcredit');
    if (variance !== null && Math.abs(variance) > rules.tolerance * 100) reasons.push('variance');
    if (scenario === 'complaint' && clean.some(d => /12315|regulator|监管/i.test(d.text))) reasons.push('regulator');
    const escalate = reasons.length > 0;
    if (missing.length) reasons.push('missing');
    if (unknown.length) reasons.push('unknown');
    const hold = missing.length > 0 || unknown.length > 0;
    const review = amount !== null && amount > rules.reviewLimit * 100;
    if (review) reasons.push('limit');
    if (!reasons.length) reasons.push('matched');
    return {decision: escalate ? 'escalate' : hold ? 'hold' : review ? 'review' : 'ready', reasons};
  }

  function analyze(input) {
    const {scenario, rules, documents} = validate(input);
    const kinds = scenario === 'invoice' ? [...required.invoice, 'credit'] : required[scenario];
    const trace = [];
    function tool(name, args, run, summarize = x => x) {
      const result = run();
      trace.push({tool: name, input: args, output: summarize(result)});
      return result;
    }
    const {quarantine, clean} = tool('screen', {documents: documents.length},
      () => screen(documents), x => ({quarantine: x.quarantine, accepted: x.clean.length}));
    const parts = clauses(clean);
    const counts = x => ({matched: x.matched, unresolved: x.pending.length});
    const {pending} = tool('extract', {clauses: parts.length, kinds: kinds.slice()},
      () => extract(parts, kinds, false), counts);
    if (pending.length) tool('retry', {clauses: pending.length, attempt: 1, budget: 1},
      () => extract(pending, kinds, true), counts);
    const {facts, unknown} = tool('verify', {documents: clean.length},
      () => verify(clean, parts, kinds), x => ({confirmedSpans: x.facts.map(f => f.id), unknown: x.unknown}));
    const reconciled = tool('reconcile', {required: required[scenario].slice()},
      () => reconcile(scenario, facts, kinds),
      x => ({...x, evidence: Object.fromEntries(kinds.map(k => [k, facts.filter(f => f.kind === k).map(f => f.id)]))}));
    const finance = tool('calculate', {rules, inputs: reconciled.inputs},
      () => calculate(scenario, rules, reconciled));
    const action = tool('route', {scenario, reviewLimit: rules.reviewLimit, unit: 'CNY'},
      () => route(scenario, rules, quarantine, clean, unknown, reconciled, finance));
    const timeline = [...documents].sort((a, b) => (a.date > b.date) - (a.date < b.date)).map(d => d.id);
    return {scenario, rules, version: '2.0', facts, timeline, quarantine, unknown, trace,
      ...reconciled, ...finance, ...action};
  }

  globalThis.Studio = Object.freeze({analyze, defaults});
})();
