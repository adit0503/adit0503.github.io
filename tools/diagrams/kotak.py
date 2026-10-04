"""Diagrams for pages/case-studies/kotak-cdc-lakehouse.html. Run: python3 tools/diagrams/kotak.py"""
import os
from dg import Diagram, inject

PAGE = os.path.join(os.path.dirname(__file__), '../../pages/case-studies/kotak-cdc-lakehouse.html')


def arch():
    d = Diagram('kotak-arch', 1100, 540, 'CDC lakehouse architecture',
                'Oracle redo logs are captured by GoldenGate, delivered to S3, appended to a bronze change log, '
                'merged by Spark on EMR or Glue into Hudi and Iceberg silver tables, built into gold datamarts, '
                'and served through Athena, Hive and BI tools. A table registry drives orchestration, reconciliation '
                'and maintenance; Glue Data Catalog and Lake Formation govern access.')
    # zones
    d.zone(16, 40, 172, 312, 'Source', 'source')
    d.zone(200, 40, 188, 312, 'Capture · CDC', 'ingest')
    d.zone(400, 40, 490, 312, 'Lakehouse on S3')
    d.zone(902, 40, 182, 312, 'Serve', 'serve')
    d.zone(16, 372, 654, 150, 'Control plane', 'ops')
    d.zone(682, 372, 402, 150, 'Governance', 'gov')

    # source + capture
    d.node('ora', 30, 138, 144, 'source', 'System of record', 'Oracle OLTP',
           ['transactions', 'folios · NAV', 'distributors', 'redo / archive logs'], mono=[3])
    d.node('gge', 214, 66, 160, 'ingest', 'CDC', 'GoldenGate Extract', ['reads redo logs'])
    d.node('trail', 214, 162, 160, 'ingest', 'Durable', 'Trail files', ['SCN-ordered'])
    d.node('ggbd', 214, 258, 160, 'ingest', 'Delivery', 'GG for Big Data', ['S3 handler · Avro'])

    # lakehouse
    d.node('bronze', 412, 66, 140, 'bronze', 'Bronze', 'Change log',
           ['append-only', 'op · scn · pos', 'by ingest_date'], mono=[1])
    d.node('spark', 576, 66, 140, 'ingest', 'Process', 'Spark merge',
           ['EMR: large tables', 'Glue: long tail', 'dedupe → MERGE'])
    d.node('silver', 740, 66, 140, 'silver', 'Silver', 'Current state',
           ['Iceberg: analytics', 'Hudi MoR: churn', 'upserts + deletes'])
    d.node('backfill', 412, 226, 140, 'ingest', 'Isolated', 'Backfill runner',
           ['off-peak window', 'partition-scoped'])
    d.node('quar', 576, 226, 140, 'warn', 'Schema drift', 'Quarantine',
           ['breaking changes', 'alert + hold'])
    d.node('gold', 740, 226, 140, 'gold', 'Gold', 'Datamarts',
           ['sales datamart', 'aggregates · SCD'])

    # serve
    d.node('athena', 914, 66, 158, 'serve', 'Query', 'Amazon Athena', ['analyst SQL'])
    d.node('hive', 914, 158, 158, 'serve', 'Batch', 'Hive on EMR', ['downstream jobs'])
    d.node('bi', 914, 250, 158, 'serve', 'Consume', 'BI & Reports', ['dashboards · MIS'])

    # control plane + governance
    d.node('reg', 30, 406, 146, 'ops', 'Config', 'Table registry', ['pk · format · SLA', '1 entry per table'], mono=[0])
    d.node('orch', 190, 406, 146, 'ops', 'Schedule', 'Orchestration', ['dependencies', 'retries · SLAs'])
    d.node('recon', 350, 406, 146, 'ops', 'Trust', 'Recon & audit', ['counts · checksums', 'lag per table'])
    d.node('maint', 510, 406, 146, 'ops', 'Hygiene', 'Maintenance', ['compaction', 'snapshot expiry'])
    d.node('cat', 696, 406, 180, 'gov', 'Metadata', 'Glue Data Catalog', ['schemas · partitions', 'Iceberg + Hudi tables'])
    d.node('lf', 890, 406, 180, 'gov', 'Access', 'Lake Formation', ['LF-tags on PII', 'column / row filters'])

    o, g, t = d['ora'], d['gge'], d['trail']
    d.arrow([o.r, (194, o.cy), (194, g.cy), g.l])
    d.arrow([g.b, t.t])
    d.arrow([t.b, d['ggbd'].t])
    bb = d['ggbd']
    d.arrow([bb.r, (395, bb.cy), (395, d['bronze'].cy), d['bronze'].l])
    d.arrow([d['bronze'].r, d['spark'].l])
    d.arrow([d['spark'].r, d['silver'].l])
    d.arrow([d['silver'].b, d['gold'].t])
    d.arrow([d['spark'].b, d['quar'].t], cls='warn')
    d.arrow([d['bronze'].b, d['backfill'].t], label='replay')
    bf = d['backfill']
    d.arrow([bf.b, (bf.cx, 336), (d['gold'].cx, 336), d['gold'].b])
    # serve bus
    bus = 896
    d.arrow([d['silver'].r, (bus, d['silver'].cy)], head=False)
    d.arrow([d['gold'].r, (bus, d['gold'].cy)], head=False)
    d.arrow([(bus, d['athena'].cy), (bus, d['bi'].cy)], head=False)
    for k in ('athena', 'hive', 'bi'):
        d.arrow([(bus, d[k].cy), d[k].l])
    # control plane links
    d.arrow([d['reg'].r, d['orch'].l], cls='ops anim')
    d.arrow([d['recon'].t, (d['recon'].cx, 354)], cls='ops soft', label='verifies', label_at=(d['recon'].cx, 362))
    d.arrow([d['maint'].t, (d['maint'].cx, 354)], cls='ops soft', label='compacts', label_at=(d['maint'].cx, 362))
    d.arrow([d['cat'].t, (d['cat'].cx, 354)], cls='gov soft', label='registers', label_at=(d['cat'].cx, 362))
    d.arrow([d['lf'].t, (d['lf'].cx, 354)], cls='gov soft', label='enforces', label_at=(d['lf'].cx, 362))

    # walkthrough badges
    for n, k in enumerate(['gge', 'ggbd', 'bronze', 'spark', 'silver', 'gold', 'athena', 'reg'], start=1):
        b = d[k]
        d.step(b.x + b.w - 2, b.y + 2, n)
    return d.render()


def merge():
    d = Diagram('kotak-merge', 900, 262, 'CDC merge ordering example',
                'Four changes to one key arrive out of order. Ordering by commit SCN selects the change at SCN 160. '
                'The first merge updates the target because 160 is greater than the stored 140; replaying the same '
                'batch is a no-op because 160 is not greater than 160.')
    d.zone(16, 16, 330, 230, 'Batch · arrival order · key folio 1042')
    rows = [('#1', 'U', 'scn=140', 'units=50', ''), ('#2', 'I', 'scn=100', 'units=10', ''),
            ('#3', 'U', 'scn=120', 'units=30', 'late file'), ('#4', 'U', 'scn=160', 'units=75', 'latest')]
    for i, (a, op, scn, val, note) in enumerate(rows):
        y = 52 + i * 46
        cls = 'warn' if note == 'late file' else ('serve solid' if note == 'latest' else 'source')
        d.raw(f'<g class="dg-node {cls}"><rect x="32" y="{y}" width="298" height="34" rx="8"/>'
              f'<text class="dg-s dg-m" x="46" y="{y + 21}">{a}</text>'
              f'<text class="dg-t dg-m" x="80" y="{y + 21}" style="font-size:12px">{op}</text>'
              f'<text class="dg-s dg-m" x="104" y="{y + 21}">{scn}</text>'
              f'<text class="dg-s dg-m" x="178" y="{y + 21}">{val}</text>'
              f'<text class="dg-k" x="318" y="{y + 21}" text-anchor="end">{note}</text></g>', layer='nodes')
    c = d.node('col', 396, 82, 170, 'ingest', 'Collapse', 'Latest per key',
               ['order by scn desc', 'row_number() = 1', '→ U @ scn 160'], mono=[0, 1, 2])
    a1 = d.node('a1', 618, 30, 266, 'serve', 'Merge · first run', 'UPDATE applied',
                ['target _commit_scn = 140', '160 > 140 → update row'], mono=[0, 1])
    a2 = d.node('a2', 618, 146, 266, 'source', 'Merge · replay', 'No-op',
                ['target _commit_scn = 160', '160 > 160 is false'], mono=[0, 1])
    d.arrow([(346, c.cy), c.l])
    d.arrow([c.r, (592, c.cy), (592, a1.cy), a1.l])
    d.arrow([(592, c.cy), (592, a2.cy), a2.l], cls='soft')
    return d.render()


if __name__ == '__main__':
    inject(PAGE, 'kotak-arch', arch())
    inject(PAGE, 'kotak-merge', merge())
    print('ok')
