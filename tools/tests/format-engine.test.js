const test = require('node:test');
const assert = require('node:assert');
const { QUESTIONS, recommend } = require('../../js/format-engine.js');

const ask = (platform, writes, engines, incremental) => recommend({ platform, writes, engines, incremental });

test('every combination has a reasoned pick and no exact tie', () => {
  let combos = [{}];
  for (const q of QUESTIONS) combos = combos.flatMap(c => q.options.map(o => ({ ...c, [q.id]: o.id })));
  assert.equal(combos.length, 48);
  for (const c of combos) {
    const r = recommend(c);
    assert.ok(r.reasons[r.pick].length, JSON.stringify(c));
    assert.notEqual(r.totals[r.pick], r.totals[r.runnerUp], `tie: ${JSON.stringify(c)} ${JSON.stringify(r.totals)}`);
  }
});

test('platform-native formats win on their platform', () => {
  for (const w of ['append', 'merge', 'upsert']) for (const e of ['spark', 'many']) for (const i of ['yes', 'no']) {
    assert.equal(ask('databricks', w, e, i).pick, 'delta');
    assert.equal(ask('cloudera', w, e, i).pick, 'iceberg');
  }
});

test('constant upserts on Spark favour Hudi, shared analytics favours Iceberg', () => {
  assert.equal(ask('aws', 'upsert', 'spark', 'yes').pick, 'hudi');
  assert.equal(ask('aws', 'append', 'many', 'no').pick, 'iceberg');
  assert.ok(ask('aws', 'upsert', 'many', 'yes').close);
});

test('unanswered questions are rejected', () => assert.throws(() => recommend({ platform: 'aws' })));
