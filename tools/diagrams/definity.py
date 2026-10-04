"""Diagrams for pages/case-studies/definity-migration.html. Run: python3 tools/diagrams/definity.py"""
import os
from dg import Diagram, inject

PAGE = os.path.join(os.path.dirname(__file__), '../../pages/case-studies/definity-migration.html')

COLS = [30, 208, 386, 564, 742, 920]   # six aligned columns, shared by both lanes
W = 150


def arch():
    d = Diagram('definity-arch', 1100, 712, 'Before and after: Cloudera on-prem to GCP',
                'Before: upstream feeds land on HDFS, Spark-Scala jobs on YARN write Hive tables, Impala SQL builds '
                'reporting logic, and downstream systems receive messages over IBM MQ. After: XML and JSON feeds land '
                'in a GCS bucket and are parsed by a Spark-Scala ingestion job on Databricks using Scalaxb-generated '
                'types; CSV and RDBMS sources on AWS are read by a Spark-Scala loader. Both write raw BigQuery tables. '
                'A Spark-SQL validation module checks business rules before data is promoted to partitioned, '
                'clustered curated tables. Translated BigQuery SQL builds an outbound table that a Java publisher '
                'reads and sends to the same IBM MQ queues, so downstream consumers are unchanged. Cloud Composer '
                'schedules every step.')
    c1, c2, c3, c4, c5, c6 = COLS

    # ---- Before lane ----
    d.zone(16, 40, 1068, 126, 'Before · Cloudera on-prem', 'source')
    by = 72
    d.node('b_src', c1, by, W, 'source', 'Sources', 'Upstream feeds', ['XML · JSON · CSV · DB'])
    d.node('b_hdfs', c2, by, W, 'source', 'Storage', 'HDFS', ['raw files · tables'])
    d.node('b_spark', c3, by, W, 'source', 'Compute', 'Spark-Scala jobs', ['on YARN'])
    d.node('b_hive', c4, by, W, 'source', 'Tables', 'Hive metastore', ['shared catalog'])
    d.node('b_imp', c5, by, W, 'source', 'Transform', 'Impala SQL', ['reporting logic'])
    d.node('b_down', c6, by, W, 'source', 'Consume', 'Downstream', ['via IBM MQ'])
    order = ['b_src', 'b_hdfs', 'b_spark', 'b_hive', 'b_imp', 'b_down']
    for a, b in zip(order, order[1:]):
        d.arrow([d[a].r, d[b].l], cls='soft')

    # ---- After lane ----
    d.zone(16, 220, 1068, 476, 'After · Google Cloud', 'ingest')
    r1, r2, r3 = 256, 370, 484
    d.node('xml', c1, r1, W, 'source', 'Feeds', 'XML / JSON', ['nested · versioned', 'XSD per XML feed'])
    d.node('aws', c1, r2, W, 'source', 'On AWS', 'CSV & RDBMS', ['CSV files on S3', 'JDBC sources'])
    d.node('gcs', c2, r1, W, 'bronze', 'Landing', 'GCS bucket', ['files as received', 'by feed / date'])
    d.node('ing', c3, r1, W, 'ingest', 'Databricks', 'XML/JSON ingest', ['Scalaxb typed parse', 'single pass'])
    d.node('load', c3, r2, W, 'ingest', 'Databricks', 'CSV/RDBMS loader', ['Spark-Scala', 'CSV · JDBC readers'])
    d.node('raw', c4, r1, W, 'bronze', 'BigQuery', 'Raw tables',
           ['typed, as parsed', 'one per feed', 'partition: load date'], h=r2 + 90 - r1)
    d.node('val', c4, r3, W, 'gov', 'Databricks', 'Validation', ['Spark-SQL rules', 'config-driven'])
    d.node('cur', c5, r1, W, 'silver', 'BigQuery', 'Curated tables', ['partitioned', 'clustered'])
    d.node('sql', c5, r2, W, 'gold', 'BigQuery SQL', 'Transforms', ['translated from', 'Impala SQL'])
    d.node('out', c5, r3, W, 'gold', 'BigQuery', 'Outbound table', ['rows to publish', 'per run'])
    d.node('pub', c6, r3, W, 'serve', 'Java', 'MQ publisher', ['reads BQ table', 'JMS client'])
    d.node('mq', c6, r2, W, 'serve', 'Messaging', 'IBM MQ', ['same queues', 'same message format'])
    d.node('down', c6, r1, W, 'serve', 'Consume', 'Downstream', ['consumers', 'unchanged'])
    d.node('comp', c3, 598, c6 + W - c3, 'ops', 'Orchestration', 'Cloud Composer',
           ['Airflow DAGs: ingest → validate → transform → publish, with dependencies and retries'])

    x, g, ld, raw = d['xml'], d['gcs'], d['load'], d['raw']
    d.arrow([x.r, g.l])
    d.arrow([g.r, d['ing'].l])
    d.arrow([d['ing'].r, (raw.x, d['ing'].cy)])
    d.arrow([d['aws'].r, ld.l], label='direct read', label_at=((c1 + W + c3) / 2, ld.cy - 14))
    d.arrow([ld.r, (raw.x, ld.cy)])
    d.arrow([raw.b, d['val'].t])
    gx = (c4 + W + c5) / 2
    v, cur = d['val'], d['cur']
    d.arrow([v.r, (gx, v.cy), (gx, cur.cy), cur.l], label='promote', label_at=(gx, (cur.y + cur.h + d['sql'].y) / 2 + 4))
    d.arrow([cur.b, d['sql'].t])
    d.arrow([d['sql'].b, d['out'].t])
    d.arrow([d['out'].r, d['pub'].l])
    d.arrow([d['pub'].t, d['mq'].b])
    d.arrow([d['mq'].t, d['down'].b])

    # orchestration: short links up from the Composer band
    cb = d['comp']
    for k in ('load', 'val', 'out', 'pub'):
        b = d[k]
        d.arrow([(b.cx, cb.y), b.b], cls='ops soft')
    d.label(d['load'].cx, cb.y - 12, 'schedules')

    # cross-lane: what moved where
    mid = 193
    bs, bi = d['b_spark'], d['b_imp']
    d.arrow([bs.b, d['ing'].t], cls='soft', label='ported', label_at=(bs.cx, mid))
    gx56 = (c5 + W + c6) / 2
    d.arrow([bi.b, (bi.cx, mid), (gx56, mid), (gx56, d['sql'].cy), d['sql'].r], cls='soft',
            label='translated', label_at=(bi.cx, mid))
    bd = d['b_down']
    d.arrow([bd.b, d['down'].t], cls='soft', label='same contract', label_at=(bd.cx + 20, mid + 14))

    for n, k in enumerate(['gcs', 'ing', 'load', 'raw', 'val', 'cur', 'sql', 'pub', 'comp'], start=1):
        b = d[k]
        d.step(b.x + b.w - 2, b.y + 2, n)
    return d.render()


def waves():
    d = Diagram('definity-waves', 820, 214, 'Migration process for one wave',
                'Each wave moves a group of related jobs: inventory and dependency mapping, translation of Spark code '
                'and Impala SQL, a parallel run on both platforms, and a data diff of counts, aggregates and row hashes. '
                'A mismatch sends the job back to translation; a match leads to cutover and then decommissioning the '
                'Cloudera job.')
    d.zone(6, 8, 808, 198, 'One wave · a group of related jobs, repeated until done', 'ingest')
    w, gap, x0, y = 116, 18, 19, 46
    steps = [
        ('inv', 'source', 'Plan', 'Inventory', ['jobs · tables', 'dependency map']),
        ('tr', 'ingest', 'Build', 'Translate', ['port Spark jobs', 'Impala → BQ SQL']),
        ('par', 'ingest', 'Prove', 'Parallel run', ['both platforms', 'same inputs']),
        ('diff', 'gov', 'Compare', 'Data diff', ['counts · sums', 'row hashes']),
        ('cut', 'serve', 'Switch', 'Cutover', ['new DAGs live', 'old jobs paused']),
        ('dec', 'source', 'Retire', 'Decommission', ['Cloudera jobs', 'and tables']),
    ]
    for i, (k, cls, kick, t, subs) in enumerate(steps):
        d.node(k, x0 + i * (w + gap), y, w, cls, kick, t, subs, solid=(k == 'cut'))
    keys = [s[0] for s in steps]
    for a, b in zip(keys, keys[1:]):
        if a == 'diff':
            d.arrow([d[a].r, d[b].l], label='match', label_at=((d[a].x + w + d[b].x) / 2, d[a].y + d[a].h + 16))
        else:
            d.arrow([d[a].r, d[b].l])
    df, tr = d['diff'], d['tr']
    ly = df.y + df.h + 34
    d.arrow([df.b, (df.cx, ly), (tr.cx, ly), tr.b], cls='warn',
            label='mismatch: fix and re-run', label_at=((df.cx + tr.cx) / 2, ly))
    for n, k in enumerate(keys, start=1):
        b = d[k]
        d.step(b.x + b.w - 2, b.y + 2, n)
    return d.render()


if __name__ == '__main__':
    inject(PAGE, 'definity-arch', arch())
    inject(PAGE, 'definity-waves', waves())
    print('ok')
