// Run with: node --test tools/tests/*.test.js
const test = require('node:test');
const assert = require('node:assert');
const { Sim, diffKeys, liveRows, mergeByCommit, randomTrial } = require('../../js/cdc-engine.js');

// Seeded so a failure can be reproduced.
function rng(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const wrong = (sim, name) => diffKeys(sim[name], sim.source);

test('changes landing out of order', () => {
  const sim = new Sim();
  sim.update(1001, 320); sim.update(1001, 450);
  sim.queue.reverse(); sim.run();
  assert.deepEqual(wrong(sim, 'arrival'), [1001]);
  assert.deepEqual(wrong(sim, 'commit'), []);
});

test('an old change delivered twice', () => {
  const sim = new Sim();
  const old = sim.update(1002, 260); sim.run();
  sim.update(1002, 310); sim.run();
  sim.redeliver(old); sim.run();
  assert.deepEqual(wrong(sim, 'arrival'), [1002]);
  assert.deepEqual(wrong(sim, 'commit'), []);
});

test('a failed batch retried after a newer one', () => {
  const sim = new Sim();
  sim.update(1003, 90); sim.fail();
  sim.update(1003, 140); sim.run();
  sim.retry();
  assert.deepEqual(wrong(sim, 'arrival'), [1003]);
  assert.deepEqual(wrong(sim, 'commit'), []);
});

test('an old update cannot revive a deleted row', () => {
  const sim = new Sim();
  sim.update(1004, 75); sim.fail();
  sim.remove(1004); sim.run();
  sim.retry();
  assert.ok(sim.arrival.has(1004));
  assert.ok(!liveRows(sim.commit).has(1004));
});

test('replaying the whole history changes nothing', () => {
  const sim = new Sim();
  sim.update(1001, 5); sim.remove(1002); sim.run();
  const before = JSON.stringify([...sim.commit]);
  assert.equal(mergeByCommit(sim.commit, sim.delivered).applied, 0);
  assert.equal(JSON.stringify([...sim.commit]), before);
});

test('5,000 random histories: commit order always matches the source', () => {
  let arrivalOk = 0;
  for (let seed = 1; seed <= 5000; seed++) {
    const result = randomTrial(rng(seed));
    assert.ok(result.commit, `seed ${seed}`);
    if (result.arrival) arrivalOk++;
  }
  assert.ok(arrivalOk < 5000, 'arrival order should fail sometimes');
  console.log(`arrival order correct in ${arrivalOk} of 5000`);
});
