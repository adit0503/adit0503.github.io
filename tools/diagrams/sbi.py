"""Diagrams for pages/case-studies/sbi-lakehouse.html. Run: python3 tools/diagrams/sbi.py"""
import os
from dg import Diagram, inject

PAGE = os.path.join(os.path.dirname(__file__), '../../pages/case-studies/sbi-lakehouse.html')


def arch():
    d = Diagram('sbi-arch', 1100, 576, 'Greenfield lakehouse architecture on Cloudera',
                'Oracle, SQL Server and MariaDB sources are ingested by NiFi flows for small and medium tables '
                'and by partitioned Spark JDBC reads for large historical tables into a bronze raw layer on HDFS. '
                'A reconciliation gate promotes passing batches to conformed silver tables built with dbt on Spark '
                'and holds failing ones. Gold star schemas and One Big Tables are built with dbt on Impala and '
                'served through Impala to dashboards, SEBI reporting and the Customer 360 and Distributor 360 '
                'service layers. Airflow and a Python framework orchestrate every step; Hive Metastore, Apache '
                'Atlas and Apache Ranger provide metadata, PII classification, lineage and access policy.')
    # zones
    d.zone(16, 40, 150, 350, 'Sources', 'source')
    d.zone(178, 40, 186, 350, 'Ingestion', 'ingest')
    d.zone(376, 40, 500, 350, 'Lakehouse on HDFS · medallion')
    d.zone(888, 40, 196, 350, 'Serve', 'serve')
    d.zone(16, 410, 584, 150, 'Orchestration', 'ops')
    d.zone(612, 410, 472, 150, 'Governance', 'gov')

    # sources + ingestion
    d.node('src', 30, 136, 122, 'source', 'RDBMS · 40TB', 'Source DBs',
           ['Oracle', 'SQL Server', 'MariaDB', 'JDBC access'], mono=[3])
    d.node('nifi', 192, 92, 158, 'ingest', 'Flow-based', 'Apache NiFi',
           ['many small tables', 'watermark deltas'])
    d.node('sjdbc', 192, 230, 158, 'ingest', 'Bulk', 'Spark JDBC',
           ['large history tables', 'partitioned reads'])

    # lakehouse
    d.node('bronze', 390, 84, 140, 'bronze', 'Bronze', 'Raw landing',
           ['as extracted', 'by load_date', 'Parquet · Hive'], mono=[1])
    d.node('gate', 554, 84, 140, 'ops', 'Gate', 'Reconciliation',
           ['L1 row counts', 'L2 checksums', 'L3 row hashes'])
    d.node('silver', 718, 84, 140, 'silver', 'Silver', 'Conformed',
           ['dbt-spark', 'typed · deduped', 'conformed keys'])
    d.node('held', 554, 240, 140, 'warn', 'On mismatch', 'Held batch',
           ['not promoted', 'exception logged'])
    d.node('gold', 718, 240, 140, 'gold', 'Gold', 'Marts',
           ['Fact / Dim star', 'OBT: C360 · D360', 'dbt-impala'])

    # serve
    d.node('impala', 902, 84, 168, 'serve', 'Query', 'Apache Impala', ['MPP SQL on HDFS'])
    d.node('dash', 926, 178, 144, 'serve', None, 'Dashboards', ['executive BI'])
    d.node('sebi', 926, 248, 144, 'serve', None, 'SEBI reports', ['regulatory filings'])
    d.node('c360', 926, 318, 144, 'serve', None, 'C360 · D360', ['service layers'])

    # orchestration + governance
    d.node('cfg', 30, 444, 166, 'ops', 'Config', 'Python framework', ['table metadata', 'watermark state'])
    d.node('af', 220, 444, 166, 'ops', 'Schedule', 'Airflow DAGs', ['dependency-driven', 'retries · SLAs'])
    d.node('audit', 410, 444, 166, 'ops', 'Trust', 'Recon audit', ['results per run', 'exception register'])
    d.node('hms', 626, 444, 140, 'gov', 'Metadata', 'Hive Metastore', ['shared schemas', 'Spark · Impala'])
    d.node('atlas', 776, 444, 140, 'gov', 'Catalog', 'Apache Atlas', ['PII classification', 'lineage graph'])
    d.node('ranger', 926, 444, 140, 'gov', 'Access', 'Apache Ranger', ['tag-based policy', 'PII masking'])

    s, n, j = d['src'], d['nifi'], d['sjdbc']
    d.arrow([s.r, (170, s.cy), (170, n.cy), n.l])
    d.arrow([(170, s.cy), (170, j.cy), j.l])
    br = d['bronze']
    d.arrow([n.r, (br.x, n.cy)])
    d.arrow([j.r, (br.cx, j.cy), br.b], label='bulk history', label_at=(br.cx, j.cy + 22))
    d.arrow([br.r, d['gate'].l])
    d.arrow([d['gate'].r, d['silver'].l])
    d.arrow([d['gate'].b, d['held'].t], cls='warn', label='fail')
    d.arrow([d['silver'].b, d['gold'].t])
    g, im = d['gold'], d['impala']
    d.arrow([g.r, (882, g.cy), (882, im.cy), im.l])
    bus = 912
    d.arrow([(bus, im.y + im.h), (bus, d['c360'].cy)], head=False)
    for k in ('dash', 'sebi', 'c360'):
        d.arrow([(bus, d[k].cy), d[k].l])

    d.arrow([d['cfg'].r, d['af'].l], cls='ops anim')
    d.arrow([d['af'].t, (d['af'].cx, 392)], cls='ops soft', label='schedules', label_at=(d['af'].cx, 400))
    d.arrow([d['audit'].t, (d['audit'].cx, 392)], cls='ops soft', label='verifies', label_at=(d['audit'].cx, 400))
    d.arrow([d['hms'].t, (d['hms'].cx, 392)], cls='gov soft', label='registers', label_at=(d['hms'].cx, 400))
    d.arrow([d['atlas'].t, (d['atlas'].cx, 392)], cls='gov soft', label='tags · traces', label_at=(d['atlas'].cx, 400))
    d.arrow([d['ranger'].t, (d['ranger'].cx, 392)], cls='gov soft', label='enforces', label_at=(d['ranger'].cx, 400))

    for i, k in enumerate(['nifi', 'sjdbc', 'bronze', 'gate', 'silver', 'gold', 'impala', 'af', 'atlas'], start=1):
        b = d[k]
        d.step(b.x + b.w - 2, b.y + 2, i)
    return d.render()


def model():
    d = Diagram('sbi-model', 820, 358, 'Dimensional model for Customer 360 and Distributor 360',
                'A transaction fact at the centre, one row per purchase, redemption, SIP instalment or switch, '
                'joins to investor (keyed on PAN), folio, scheme, distributor (keyed on ARN) and date dimensions. '
                'Two One Big Tables, customer_360 and distributor_360, are flattened from the star for serving.')
    d.zone(16, 16, 580, 326, 'Star schema · source of truth')
    d.zone(620, 16, 184, 326, 'One Big Table · serving', 'serve')

    inv = d.node('inv', 32, 52, 152, 'silver', 'Dim', 'dim_investor', ['key: PAN', 'tax status · KYC'], mono=[0])
    fol = d.node('fol', 32, 160, 152, 'silver', 'Dim', 'dim_folio', ['folio number', 'holding mode'])
    sch = d.node('sch', 428, 52, 152, 'silver', 'Dim', 'dim_scheme', ['plan · option', 'SEBI category'])
    dis = d.node('dis', 428, 160, 152, 'silver', 'Dim', 'dim_distributor', ['key: ARN code', 'channel · region'], mono=[0])
    f = d.node('fact', 220, 84, 172, 'gold', 'Fact · per txn', 'fact_transaction',
               ['purchase · redemption', 'SIP · switch in / out', 'amount · units · NAV', 'FK to each dim'],
               solid=True)
    dt = d.node('date', 230, 236, 152, 'silver', 'Dim', 'dim_date', ['calendar + fiscal', 'business-day flag'])

    mx_l, mx_r = 202, 410
    d.arrow([inv.r, (mx_l, inv.cy), (mx_l, f.y + 34), (f.x, f.y + 34)], cls='', head=False)
    d.arrow([fol.r, (mx_l, fol.cy), (mx_l, f.y + f.h - 34), (f.x, f.y + f.h - 34)], cls='', head=False)
    d.arrow([sch.l, (mx_r, sch.cy), (mx_r, f.y + 34), (f.x + f.w, f.y + 34)], cls='', head=False)
    d.arrow([dis.l, (mx_r, dis.cy), (mx_r, f.y + f.h - 34), (f.x + f.w, f.y + f.h - 34)], cls='', head=False)
    d.arrow([dt.t, f.b], cls='', head=False)

    c = d.node('c360', 634, 60, 156, 'serve', 'OBT', 'customer_360',
               ['1 row per investor', 'folios · SIPs · flows', 'distributor links'])
    r = d.node('d360', 634, 200, 156, 'serve', 'OBT', 'distributor_360',
               ['1 row per ARN', 'gross / net sales', 'investor counts'])
    y0 = 179
    d.arrow([(596, y0), (612, y0)], head=False)
    d.arrow([(612, y0), (612, c.cy), c.l])
    d.arrow([(612, y0), (612, r.cy), r.l])
    return d.render()


def recon():
    d = Diagram('sbi-recon', 820, 346, 'Reconciliation gate',
                'The same date window is read from the source database and from bronze. Three levels of checks '
                'run in Spark: row counts per table and partition, aggregate checksums on amount and units per '
                'business date, and a keyed row-hash comparison. Every result is written to a recon_audit table '
                'that feeds a dashboard. If every check passes, the batch is promoted to silver; if any fails, '
                'the batch is held and the exception is logged.')
    src = d.node('src', 16, 40, 150, 'source', 'Source side', 'Source query',
                 ['pushdown via JDBC', 'same date window'])
    brz = d.node('brz', 16, 176, 150, 'bronze', 'Lake side', 'Bronze slice', ['same date window'])
    d.zone(196, 16, 232, 314, 'Checks · run in Spark', 'ops')
    l1 = d.node('l1', 210, 46, 204, 'ops', 'L1', 'Row counts', ['per table · partition'])
    l2 = d.node('l2', 210, 132, 204, 'ops', 'L2', 'Aggregate checksums',
                ['sum(amount), sum(units)', 'per business date'], mono=[0])
    l3 = d.node('l3', 210, 234, 204, 'ops', 'L3', 'Row-level hash',
                ['sha2 per key, full join', 'missing · extra · changed'])
    a = d.node('audit', 456, 104, 150, 'ops', 'Record', 'recon_audit',
               ['one row per check', 'expected vs actual', 'status · cause'], solid=True)
    db = d.node('dash', 456, 252, 150, 'ops', 'Report', 'Recon dashboard', ['trend per table'])
    p = d.node('promote', 640, 46, 164, 'serve', 'All pass', 'Promote', ['bronze → silver', 'DAG continues'])
    h = d.node('hold', 640, 176, 164, 'warn', 'Any fail', 'Hold', ['silver untouched', 'alert + triage',
                                                                  'known cause → logged'])

    bx = 182
    d.arrow([src.r, (bx, src.cy)], head=False)
    d.arrow([brz.r, (bx, brz.cy)], head=False)
    d.arrow([(bx, l1.cy), (bx, l3.cy)], head=False)
    for l in (l1, l2, l3):
        d.arrow([(bx, l.cy), l.l])
    ax = 436
    for l in (l1, l2, l3):
        d.arrow([l.r, (ax, l.cy)], head=False)
    d.arrow([(ax, l1.cy), (ax, l3.cy)], head=False)
    d.arrow([(ax, a.cy), a.l])
    d.arrow([a.b, db.t], cls='soft')
    ox = 624
    d.arrow([a.r, (ox, a.cy)], head=False)
    d.arrow([(ox, a.cy), (ox, p.cy), p.l])
    d.arrow([(ox, a.cy), (ox, h.cy), h.l], cls='warn')
    return d.render()


if __name__ == '__main__':
    inject(PAGE, 'sbi-arch', arch())
    inject(PAGE, 'sbi-model', model())
    inject(PAGE, 'sbi-recon', recon())
    print('ok')
