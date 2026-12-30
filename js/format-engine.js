/* Table format recommendation rules. No DOM access, so tools/tests can run it in Node.
   Each option adds weight and a reason to one or more formats. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.FormatEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var FORMATS = {
    iceberg: { name: 'Apache Iceberg', article: '../knowledge/lakehouse/iceberg-deep-dive.html',
      cost: 'Plan for maintenance: snapshot expiry, compaction and orphan file cleanup are scheduled jobs that you own.' },
    delta: { name: 'Delta Lake', article: '../knowledge/lakehouse/delta-lake.html',
      cost: 'Outside Databricks, check that each engine supports the table features you turn on. Support varies.' },
    hudi: { name: 'Apache Hudi', article: '../knowledge/lakehouse/hudi.html',
      cost: 'It has the most settings to learn: index type, compaction and cleaning all need tuning for each workload.' }
  };

  var QUESTIONS = [
    { id: 'platform', text: 'Where will the tables live?', options: [
      { id: 'databricks', label: 'Databricks', adds: { delta: [5, 'Delta is the native format on Databricks, so its tooling and optimizations assume it.'] } },
      { id: 'aws', label: 'AWS (Athena, Glue, EMR)', adds: { iceberg: [2, 'Athena can write and maintain Iceberg tables. It can only read Delta and Hudi.'] } },
      { id: 'cloudera', label: 'Cloudera', adds: { iceberg: [8, 'Cloudera supports Iceberg across Spark, Hive and Impala.'] } },
      { id: 'mixed', label: 'Several, or undecided', adds: { iceberg: [2, 'Iceberg is the easiest format to move between vendors.'] } }
    ] },
    { id: 'writes', text: 'How do rows change?', options: [
      { id: 'append', label: 'Mostly new rows', adds: { iceberg: [1, 'Append-heavy tables suit its snapshot model.'], delta: [1, 'Append-heavy tables suit its transaction log.'] } },
      { id: 'merge', label: 'Some updates, in batches', adds: { iceberg: [1, 'MERGE handles batch updates well.'], delta: [1, 'MERGE handles batch updates well.'] } },
      { id: 'upsert', label: 'Constant updates by key', adds: { hudi: [4, 'Hudi was built for frequent upserts: record indexes find rows quickly, and merge-on-read avoids rewriting files each time.'] } }
    ] },
    { id: 'engines', text: 'What reads and writes the tables?', options: [
      { id: 'spark', label: 'Mainly Spark', adds: { delta: [1, 'Spark is where Delta support is strongest.'], hudi: [1, 'Spark is where Hudi support is strongest.'] } },
      { id: 'many', label: 'Several engines', adds: { iceberg: [3, 'Iceberg has the broadest support across query engines and warehouses.'] } }
    ] },
    { id: 'incremental', text: 'Do downstream jobs need only the rows that changed?', options: [
      { id: 'yes', label: 'Yes', adds: { hudi: [2, 'Incremental queries are a core Hudi feature.'], delta: [2, 'Change Data Feed exposes row-level changes.'] } },
      { id: 'no', label: 'No', adds: {} }
    ] }
  ];

  function recommend(answers) {
    var totals = { iceberg: 0, delta: 0, hudi: 0 }, reasons = { iceberg: [], delta: [], hudi: [] };
    QUESTIONS.forEach(function (q) {
      var option = q.options.filter(function (o) { return o.id === answers[q.id]; })[0];
      if (!option) throw new Error('Unanswered: ' + q.id);
      Object.keys(option.adds).forEach(function (f) {
        totals[f] += option.adds[f][0];
        reasons[f].push(option.adds[f][1]);
      });
    });
    var ranked = Object.keys(totals).sort(function (a, b) { return totals[b] - totals[a]; });
    return { pick: ranked[0], runnerUp: ranked[1], close: totals[ranked[0]] - totals[ranked[1]] <= 1, totals: totals, reasons: reasons };
  }

  return { FORMATS: FORMATS, QUESTIONS: QUESTIONS, recommend: recommend };
});
