"""Reference blueprint for pages/architecture.html. Run: python3 tools/diagrams/architecture.py"""
import os
from dg import Diagram, inject

PAGE = os.path.join(os.path.dirname(__file__), '../../pages/architecture.html')


def gate(d, cx, cy, label):
    s = 11
    d.raw(f'<g class="dg-node warn solid"><rect x="{cx - s}" y="{cy - s}" width="{2 * s}" height="{2 * s}" rx="4" '
          f'transform="rotate(45 {cx} {cy})"/></g>', layer='top')
    d.text(cx, cy + 4, '✓', cls='dg-t', anchor='middle')
    d.label(cx, 206, label)


def blueprint():
    d = Diagram('blueprint', 1100, 540, 'Reference lakehouse blueprint',
                'Sources (databases, files, event streams) are ingested by log-based CDC, batch extract or streaming into '
                'an immutable bronze layer, promoted through a reconciliation gate to conformed silver, through a test gate '
                'to gold data products, and served to SQL engines, BI and ML. A control plane (registry, orchestration, '
                'maintenance, observability) and a governance plane (catalog, lineage and tags, access policy) span all layers.')
    d.zone(16, 40, 152, 312, 'Sources', 'source')
    d.zone(180, 40, 170, 312, 'Ingest', 'ingest')
    d.zone(364, 40, 520, 312, 'Lakehouse')
    d.zone(898, 40, 186, 312, 'Serve', 'serve')
    d.zone(16, 372, 652, 150, 'Control plane', 'ops')
    d.zone(682, 372, 402, 150, 'Governance', 'gov')

    for i, (k, t, s) in enumerate([('db', 'Databases', 'Oracle · MSSQL'), ('files', 'Files & feeds', 'XML · JSON · CSV'),
                                   ('ev', 'Event streams', 'apps · clicks')]):
        d.node(k, 30, 80 + i * 96, 124, 'source', '', t, [s])
    for i, (k, t, s) in enumerate([('cdc', 'Log-based CDC', 'GoldenGate · DMS'), ('batch', 'Batch extract', 'JDBC · NiFi'),
                                   ('stream', 'Streaming', 'Kafka · MSK')]):
        d.node(k, 194, 80 + i * 96, 142, 'ingest', '', t, [s])

    d.node('bronze', 380, 74, 140, 'bronze', 'Bronze', 'Raw change log', ['immutable', 'append-only', 'replayable'])
    d.node('silver', 558, 74, 140, 'silver', 'Silver', 'Conformed', ['typed · deduped', 'current + history', 'SCD where needed'])
    d.node('gold', 736, 74, 136, 'gold', 'Gold', 'Data products', ['star schema · OBT', '360 views', 'ML features'])
    d.node('fmt', 380, 236, 492, 'silver', 'Storage', 'Open table formats on object storage',
           ['Iceberg · Hudi · Delta on S3 / GCS / HDFS · ACID · time travel · schema evolution'])

    for i, (k, t, s) in enumerate([('sql', 'SQL engines', 'Athena · Impala · BQ'), ('bi', 'BI & reports', 'dashboards · regulatory'),
                                   ('ml', 'ML & AI', 'scoring · RAG')]):
        d.node(k, 912, 80 + i * 96, 160, 'serve', '', t, [s])

    # sources -> ingest
    for a, b in (('db', 'cdc'), ('files', 'batch'), ('ev', 'stream')):
        d.arrow([d[a].r, d[b].l])
    # ingest -> bronze via bus
    bus = 358
    for k in ('cdc', 'batch', 'stream'):
        d.arrow([d[k].r, (bus, d[k].cy)], head=False)
    d.arrow([(bus, d['cdc'].cy), (bus, d['stream'].cy)], head=False)
    d.arrow([(bus, d['bronze'].cy), d['bronze'].l])
    # layer promotion with gates
    d.arrow([d['bronze'].r, d['silver'].l])
    d.arrow([d['silver'].r, d['gold'].l])
    gate(d, 539, d['bronze'].cy, 'recon gate')
    gate(d, 717, d['bronze'].cy, 'test gate')
    # layers sit on table formats
    for k in ('bronze', 'silver', 'gold'):
        d.arrow([d[k].b, (d[k].cx, d['fmt'].y)], cls='soft', head=False)
    # gold -> serve via bus
    sb = 892
    d.arrow([d['gold'].r, (sb, d['gold'].cy)], head=False)
    d.arrow([(sb, d['sql'].cy), (sb, d['ml'].cy)], head=False)
    for k in ('sql', 'bi', 'ml'):
        d.arrow([(sb, d[k].cy), d[k].l])

    # control plane
    for i, (k, t, s1, s2) in enumerate([
            ('reg', 'Table registry', 'config as code', 'keys · SLAs · PII'),
            ('orch', 'Orchestration', 'Airflow · Composer', 'generated DAGs'),
            ('maint', 'Maintenance', 'compaction', 'snapshot expiry'),
            ('obs', 'Observability', 'freshness · lag', 'cost per table')]):
        d.node(k, 30 + i * 160, 414, 146, 'ops', '', t, [s1, s2])
    for i, (k, t, s1, s2) in enumerate([
            ('cat', 'Catalog', 'Glue · HMS', 'Unity Catalog'),
            ('lin', 'Lineage & tags', 'Atlas · PII', 'propagation'),
            ('acc', 'Access policy', 'tag-based grants', 'column masking')]):
        d.node(k, 696 + i * 128, 414, 120, 'gov', '', t, [s1, s2])
    d.arrow([d['reg'].r, d['orch'].l], cls='ops anim')
    for k, lbl in (('maint', 'compacts'), ('obs', 'measures')):
        d.arrow([d[k].t, (d[k].cx, 354)], cls='ops soft', label=lbl, label_at=(d[k].cx, 362))
    d.arrow([d['orch'].t, (d['orch'].cx, 354)], cls='ops soft', label='runs', label_at=(d['orch'].cx, 362))
    for k, lbl in (('lin', 'tags'), ('acc', 'enforces')):
        d.arrow([d[k].t, (d[k].cx, 354)], cls='gov soft', label=lbl, label_at=(d[k].cx, 362))
    return d.render()


if __name__ == '__main__':
    inject(PAGE, 'blueprint', blueprint())
    print('ok')
