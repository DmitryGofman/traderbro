#!/usr/bin/env node
'use strict';
/*
 * Extraction eval harness (BUILD_PLAN Phase 2).
 * For each eval/screenshots/<name>.(png|jpg) with a matching
 * eval/expected/<name>.json, calls the same vision prompt the app uses
 * (pulled live from index.html so they can never drift) and diffs the
 * numeric fields. Prompt changes must not regress this.
 *
 * Usage: ANTHROPIC_API_KEY=sk-ant-... node eval/run.js
 */
const fs = require('fs');
const path = require('path');

const KEY = process.env.ANTHROPIC_API_KEY;
if (!KEY) { console.error('Set ANTHROPIC_API_KEY to run the eval.'); process.exit(1); }

const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const m = html.match(/const EXTRACT_SYS = `([\s\S]*?)`;/);
if (!m) { console.error('EXTRACT_SYS prompt not found in index.html'); process.exit(1); }
const SYSTEM = m[1];

const shotsDir = path.join(__dirname, 'screenshots');
const expDir = path.join(__dirname, 'expected');

async function extract(file) {
  const buf = fs.readFileSync(file);
  const media = file.endsWith('.png') ? 'image/png' : 'image/jpeg';
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-api-key': KEY, 'anthropic-version': '2023-06-01' },
    body: JSON.stringify({
      model: 'claude-sonnet-5', max_tokens: 1500, temperature: 0, system: SYSTEM,
      messages: [{ role: 'user', content: [
        { type: 'image', source: { type: 'base64', media_type: media, data: buf.toString('base64') } },
        { type: 'text', text: 'Extract the trade data from this screenshot.' }
      ] }]
    })
  });
  if (!r.ok) throw new Error('API ' + r.status + ': ' + (await r.text()).slice(0, 200));
  const data = await r.json();
  return JSON.parse((data.content?.[0]?.text || '').replace(/```json|```/g, '').trim());
}

const near = (a, b) => typeof a === 'number' && typeof b === 'number' ? Math.abs(a - b) < 1e-6 : a === b;

function diff(expected, got, prefix = '') {
  const errs = [];
  for (const [k, v] of Object.entries(expected)) {
    if (k === 'executions') {
      const gotEx = (got.executions || []).map(e => e.qty + '@' + e.price).sort();
      const expEx = v.map(e => e.qty + '@' + e.price).sort();
      if (JSON.stringify(gotEx) !== JSON.stringify(expEx))
        errs.push(prefix + 'executions: expected [' + expEx + '] got [' + gotEx + ']');
    } else if (v && typeof v === 'object') {
      errs.push(...diff(v, got[k] || {}, prefix + k + '.'));
    } else if (!near(got[k], v)) {
      errs.push(prefix + k + ': expected ' + JSON.stringify(v) + ' got ' + JSON.stringify(got[k]));
    }
  }
  return errs;
}

(async () => {
  let fails = 0;
  const files = fs.readdirSync(shotsDir).filter(f => /\.(png|jpe?g)$/i.test(f));
  if (!files.length) { console.log('No screenshots in eval/screenshots — add some.'); return; }
  for (const f of files) {
    const name = f.replace(/\.(png|jpe?g)$/i, '');
    const expFile = path.join(expDir, name + '.json');
    if (!fs.existsSync(expFile)) { console.log('SKIP ' + name + ' (no expected json)'); continue; }
    const expected = JSON.parse(fs.readFileSync(expFile, 'utf8'));
    try {
      const got = await extract(path.join(shotsDir, f));
      const errs = diff(expected, got);
      if (errs.length) { fails++; console.log('FAIL ' + name + '\n  ' + errs.join('\n  ')); }
      else console.log('PASS ' + name);
    } catch (e) { fails++; console.log('FAIL ' + name + ' — ' + e.message); }
  }
  process.exit(fails ? 1 : 0);
})();
