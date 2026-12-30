/* CDC merge simulator. No DOM access, so tools/tests can run it in Node.
   A change is { scn, op: 'I' | 'U' | 'D', key, units }; scn is the source commit order. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.CdcEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // Keep only the highest-SCN change per key.
  function latestPerKey(changes) {
    var latest = new Map();
    changes.forEach(function (c) {
      var seen = latest.get(c.key);
      if (!seen || c.scn > seen.scn) latest.set(c.key, c);
    });
    return latest;
  }

  // Trusts arrival order: whatever lands last wins.
  function mergeByArrival(target, batch) {
    batch.forEach(function (c) {
      if (c.op === 'D') target.delete(c.key);
      else target.set(c.key, { units: c.units, scn: c.scn });
    });
  }

  // Collapses the batch per key, then applies a change only if it is newer than the
  // stored row. Deletes leave a tombstone, so an older change can't revive the key.
  function mergeByCommit(target, batch) {
    var applied = 0;
    latestPerKey(batch).forEach(function (c, key) {
      var row = target.get(key);
      if (row && c.scn <= row.scn) return;
      target.set(key, { units: c.units, scn: c.scn, deleted: c.op === 'D' });
      applied++;
    });
    return { applied: applied, skipped: batch.length - applied };
  }

  function liveRows(table) {
    var rows = new Map();
    table.forEach(function (row, key) { if (!row.deleted) rows.set(key, row); });
    return rows;
  }

  // Keys whose live value differs between two tables.
  function diffKeys(a, b) {
    var left = liveRows(a), right = liveRows(b), keys = [];
    new Set(Array.from(left.keys()).concat(Array.from(right.keys()))).forEach(function (k) {
      var l = left.get(k), r = right.get(k);
      if (!l || !r || l.units !== r.units) keys.push(k);
    });
    return keys;
  }

  function Sim() {
    this.scn = 100;
    this.nextKey = 1001;
    this.source = new Map();
    this.arrival = new Map();
    this.commit = new Map();
    this.queue = [];      // landed, not merged yet
    this.failed = [];     // batches whose job failed
    this.delivered = [];  // every change that reached a merge
    var self = this;
    [120, 200, 80, 60].forEach(function (units) { self.insert(units); });
    this.run();
  }

  Sim.prototype._emit = function (op, key, units) {
    var c = { scn: ++this.scn, op: op, key: key, units: units };
    if (op === 'D') this.source.delete(key);
    else this.source.set(key, { units: units, scn: c.scn });
    this.queue.push(c);
    return c;
  };
  Sim.prototype.insert = function (units) { return this._emit('I', this.nextKey++, units); };
  Sim.prototype.update = function (key, units) { return this._emit('U', key, units); };
  Sim.prototype.remove = function (key) { return this._emit('D', key, null); };

  Sim.prototype.shuffle = function (rand) {
    var q = this.queue;
    if (q.length < 2) return;
    var before = q.slice();
    for (var i = q.length - 1; i > 0; i--) {
      var j = Math.floor(rand() * (i + 1));
      var t = q[i]; q[i] = q[j]; q[j] = t;
    }
    // A shuffle that changes nothing would look like a broken button.
    if (q.every(function (c, n) { return c === before[n]; })) q.reverse();
  };

  // Deliver an already merged change a second time.
  Sim.prototype.redeliver = function (change) {
    this.queue.push(Object.assign({}, change, { duplicate: true }));
  };

  Sim.prototype._merge = function (batch) {
    mergeByArrival(this.arrival, batch);
    var result = mergeByCommit(this.commit, batch);
    this.delivered = this.delivered.concat(batch);
    return result;
  };
  Sim.prototype.run = function () {
    var batch = this.queue;
    this.queue = [];
    return this._merge(batch);
  };
  Sim.prototype.fail = function () {
    if (this.queue.length) this.failed.push(this.queue);
    this.queue = [];
  };
  Sim.prototype.retry = function () {
    return this._merge(this.failed.shift() || []);
  };

  // Distinct changes that have not reached a merge yet.
  Sim.prototype.outstanding = function () {
    var seen = new Set(this.delivered.map(function (c) { return c.scn; }));
    var waiting = new Set();
    this.failed.concat([this.queue]).forEach(function (batch) {
      batch.forEach(function (c) { if (!seen.has(c.scn)) waiting.add(c.scn); });
    });
    return waiting.size;
  };

  // What a correct table holds, given only the changes delivered so far.
  Sim.prototype.expected = function () {
    var table = new Map();
    latestPerKey(this.delivered).forEach(function (c, key) {
      table.set(key, { units: c.units, scn: c.scn, deleted: c.op === 'D' });
    });
    return table;
  };

  // One random history with every fault type. All batches are delivered by the end,
  // so a correct table must equal the source.
  function randomTrial(rand) {
    var sim = new Sim();
    function pick(list) { return list[Math.floor(rand() * list.length)]; }
    for (var i = 0; i < 40; i++) {
      var r = rand(), keys = Array.from(sim.source.keys());
      if (r < 0.1 || !keys.length) sim.insert(1 + Math.floor(rand() * 999));
      else if (r < 0.45) sim.update(pick(keys), 1 + Math.floor(rand() * 999));
      else if (r < 0.52) sim.remove(pick(keys));
      else if (r < 0.62) sim.shuffle(rand);
      else if (r < 0.70) sim.redeliver(pick(sim.delivered));
      else if (r < 0.77) sim.fail();
      else if (r < 0.84) sim.retry();
      else sim.run();
    }
    sim.run();
    while (sim.failed.length) sim.retry();
    return {
      arrival: diffKeys(sim.arrival, sim.source).length === 0,
      commit: diffKeys(sim.commit, sim.source).length === 0
    };
  }

  return { Sim: Sim, diffKeys: diffKeys, liveRows: liveRows, mergeByCommit: mergeByCommit, randomTrial: randomTrial };
});
