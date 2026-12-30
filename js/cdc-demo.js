(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    var E = window.CdcEngine;
    var $ = function (id) { return document.getElementById(id); };
    var sim, scenario, step, shown;

    var SCENARIOS = {
      late: [
        ['Folio 1001 changes twice in Oracle: first to 320 units, then to 450.', function () { sim.update(1001, 320); sim.update(1001, 450); }],
        ['An upload retry makes the two changes land in the wrong order.', function () { sim.queue.reverse(); }],
        ['The merge runs. Arrival order finishes on 320, the older value. Commit order keeps 450.', function () { sim.run(); }]
      ],
      duplicate: [
        ['Folio 1002 goes to 260 units and is merged. Both tables are correct.', function () { sim.update(1002, 260); sim.run(); }],
        ['It then goes to 310 units and is merged. Still correct.', function () { sim.update(1002, 310); sim.run(); }],
        ['The first change is delivered a second time.', function () {
          sim.redeliver(sim.delivered.filter(function (c) { return c.key === 1002 && c.units === 260; })[0]);
        }],
        ['The merge runs. Arrival order goes back to 260. Commit order sees an SCN it has already passed and skips it.', function () { sim.run(); }]
      ],
      retry: [
        ['Folio 1003 goes to 90 units, but the merge job fails before it commits.', function () { sim.update(1003, 90); sim.fail(); }],
        ['The folio goes to 140 units, and the next job succeeds.', function () { sim.update(1003, 140); sim.run(); }],
        ['The failed batch is retried. Arrival order overwrites 140 with 90. Commit order ignores the older change.', function () { sim.retry(); }]
      ],
      revive: [
        ['Folio 1004 goes to 75 units, but the merge job fails before it commits.', function () { sim.update(1004, 75); sim.fail(); }],
        ['The folio is closed in Oracle, and the delete is merged. The row leaves both tables.', function () { sim.remove(1004); sim.run(); }],
        ['The failed batch is retried. Arrival order brings the closed folio back. Commit order kept a tombstone for it, so it stays deleted.', function () { sim.retry(); }]
      ]
    };

    function el(tag, className, text) {
      var node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    }
    function plural(n, word) { return n + ' ' + word + (n === 1 ? '' : 's'); }
    function pick(list) { return list[Math.floor(Math.random() * list.length)]; }

    function renderTable(name, table, wrongKeys) {
      var body = $('cdc-' + name).tBodies[0];
      var live = E.liveRows(table);
      var keys = Array.from(new Set(Array.from(live.keys()).concat(wrongKeys))).sort();
      body.textContent = '';
      keys.forEach(function (key) {
        var row = live.get(key), wrong = wrongKeys.indexOf(key) !== -1;
        var tr = el('tr', wrong ? 'is-wrong' : '');
        var before = shown[name] && shown[name].get(key);
        if (shown[name] && row && (!before || before.scn !== row.scn)) tr.classList.add('is-changed');
        tr.appendChild(el('td', '', String(key)));
        tr.appendChild(el('td', '', row ? String(row.units) : 'missing'));
        tr.appendChild(el('td', '', row ? String(row.scn) : '–'));
        tr.appendChild(el('td', 'cdc-mark', wrong ? '✕ wrong' : ''));
        body.appendChild(tr);
      });
      shown[name] = live;
    }

    function renderStatus(name, wrongKeys, waiting) {
      var node = $('cdc-' + name + '-status');
      node.className = 'cdc-status ' + (wrongKeys.length ? 'bad' : 'good');
      node.textContent = wrongKeys.length ? plural(wrongKeys.length, 'wrong row')
        : waiting ? 'Correct so far, ' + plural(waiting, 'change') + ' to come'
        : 'Matches the source';
    }

    function chip(c) {
      var names = { I: 'insert', U: 'update', D: 'delete' };
      var text = 'SCN ' + c.scn + ' · ' + names[c.op] + ' ' + c.key + (c.op === 'D' ? '' : ' → ' + c.units);
      return el('li', 'cdc-chip op-' + c.op, text + (c.duplicate ? ' · duplicate' : ''));
    }

    function render() {
      var expected = sim.expected(), waiting = sim.outstanding();
      renderTable('source', sim.source, []);
      ['arrival', 'commit'].forEach(function (name) {
        var wrong = E.diffKeys(sim[name], expected);
        renderTable(name, sim[name], wrong);
        renderStatus(name, wrong, waiting);
      });

      var queue = $('cdc-queue');
      queue.textContent = '';
      sim.queue.forEach(function (c) { queue.appendChild(chip(c)); });
      if (!sim.queue.length) queue.appendChild(el('li', 'cdc-empty', 'Nothing waiting. Change a row in the source to send something.'));

      var failed = sim.failed.reduce(function (n, b) { return n + b.length; }, 0);
      $('cdc-failed').textContent = sim.failed.length
        ? plural(sim.failed.length, 'failed batch').replace('batchs', 'batches') + ' waiting for a retry (' + plural(failed, 'change') + ')' : '';

      var rows = sim.source.size;
      $('cdc-insert').disabled = rows >= 7;
      $('cdc-update').disabled = !rows;
      $('cdc-delete').disabled = !rows;
      $('cdc-shuffle').disabled = sim.queue.length < 2;
      $('cdc-run').disabled = $('cdc-fail').disabled = !sim.queue.length;
      $('cdc-retry').disabled = !sim.failed.length;
    }

    function say(text) { $('cdc-story').textContent = text; }

    function endScenario() {
      scenario = null;
      $('cdc-next').hidden = true;
      document.querySelectorAll('[data-scenario]').forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
    }

    function nextStep() {
      var steps = SCENARIOS[scenario], current = steps[step++];
      current[1]();
      say('Step ' + step + ' of ' + steps.length + '. ' + current[0]);
      $('cdc-next').hidden = step >= steps.length;
      render();
    }

    function reset() {
      sim = new E.Sim();
      shown = {};
      endScenario();
    }

    document.querySelectorAll('[data-scenario]').forEach(function (button) {
      button.addEventListener('click', function () {
        reset();
        render();
        scenario = button.getAttribute('data-scenario');
        step = 0;
        button.setAttribute('aria-pressed', 'true');
        nextStep();
      });
    });
    $('cdc-next').addEventListener('click', function () {
      nextStep();
      // The button hides on the last step; don't drop keyboard focus.
      if ($('cdc-next').hidden) $('cdc-story').focus();
    });

    // Manual controls leave the guided scenario but keep its data.
    function manual(id, action) {
      $(id).addEventListener('click', function () {
        endScenario();
        say(action());
        render();
      });
    }
    function units() { return 10 * (1 + Math.floor(Math.random() * 60)); }
    function mergeText(r) {
      return 'Merged. Commit order applied ' + plural(r.applied, 'change') + ' and skipped ' + r.skipped + ' that a newer change had replaced.';
    }

    manual('cdc-insert', function () { var c = sim.insert(units()); return 'Folio ' + c.key + ' opened with ' + c.units + ' units.'; });
    manual('cdc-update', function () {
      var key = pick(Array.from(sim.source.keys())), old = sim.source.get(key).units, next;
      do { next = units(); } while (next === old);
      sim.update(key, next);
      return 'Folio ' + key + ' went from ' + old + ' to ' + next + ' units.';
    });
    manual('cdc-delete', function () { var c = sim.remove(pick(Array.from(sim.source.keys()))); return 'Folio ' + c.key + ' closed.'; });
    manual('cdc-shuffle', function () { sim.shuffle(Math.random); return 'The waiting changes are now out of order.'; });
    manual('cdc-duplicate', function () { var c = pick(sim.delivered); sim.redeliver(c); return 'SCN ' + c.scn + ' was already merged, and is being delivered again.'; });
    manual('cdc-fail', function () { sim.fail(); return 'The job failed before committing. Neither table changed. Retry it now, or merge something newer first.'; });
    manual('cdc-run', function () { return mergeText(sim.run()); });
    manual('cdc-retry', function () { return mergeText(sim.retry()); });
    manual('cdc-reset', function () { reset(); return 'Reset. All three tables match.'; });

    $('cdc-stress').addEventListener('click', function () {
      var total = 1000, arrival = 0, commit = 0;
      for (var i = 0; i < total; i++) {
        var result = E.randomTrial(Math.random);
        if (result.arrival) arrival++;
        if (result.commit) commit++;
      }
      $('cdc-stress-arrival').textContent = arrival.toLocaleString('en-US');
      $('cdc-stress-commit').textContent = commit.toLocaleString('en-US');
      $('cdc-stress-result').hidden = false;
    });

    reset();
    render();
    $('cdc-app').hidden = false;
  });
})();
