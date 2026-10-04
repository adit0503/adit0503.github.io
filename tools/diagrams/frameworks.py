"""Diagrams for pages/frameworks.html. Run: python3 tools/diagrams/frameworks.py"""
import os
from dg import Diagram, inject

PAGE = os.path.join(os.path.dirname(__file__), '../../pages/frameworks.html')


def ingestion():
    d = Diagram('fw-ingest', 1040, 412, 'Metadata-driven ingestion framework',
                'A schema-validated table registry generates an Airflow DAG. Each task runs the planner for one '
                'table, which picks an extractor plugin (GoldenGate CDC files, JDBC, NiFi landing or files), applies '
                'standard transform steps and an optional custom hook, and hands the result to a writer plugin '
                '(Iceberg, Hudi, Delta or Hive). After the write, hooks run reconciliation, write the audit log, '
                'apply catalog tags and schedule table maintenance.')
    top, zh = 16, 380
    z_cfg = d.zone(16, top, 180, zh, 'Control', 'ops')
    z_ext = d.zone(216, top, 180, zh, 'Extractors', 'ingest')
    z_trn = d.zone(416, top, 180, zh, 'Transform')
    z_wri = d.zone(616, top, 180, zh, 'Writers', 'serve')
    z_hk = d.zone(816, top, 208, zh, 'After-write hooks', 'gov')

    # control column
    reg = d.node('reg', 28, 50, 156, 'ops', 'Config', 'Table registry',
                 ['YAML · 1 per table', 'schema-validated'])
    dag = d.node('dag', 28, 170, 156, 'ops', 'Generated', 'Airflow DAG',
                 ['task group per table'])
    plan = d.node('plan', 28, 274, 156, 'ops', 'Per run', 'Planner',
                  ['resolve plugins', 'read watermark'])

    # extractors
    ext = [('GoldenGate CDC', 'trail files on S3'), ('JDBC pull', 'watermark column'),
           ('NiFi landing', 'flows to HDFS'), ('Files', 'CSV · JSON · XML')]
    for i, (t, s) in enumerate(ext):
        d.node(f'e{i}', 228, 50 + i * 82, 156, 'ingest', None, t, [s])

    # transform
    d.node('std', 428, 50, 156, 'silver', 'Always', 'Standard steps',
           ['cast · rename', 'dedupe on key', 'audit columns'])
    d.node('hook', 428, 222, 156, 'silver', 'Optional', 'Custom transform',
           ['per-table Python', 'DataFrame in / out'])

    # writers
    wri = [('Iceberg', 'MERGE INTO'), ('Hudi', 'upsert · precombine'),
           ('Delta', 'MERGE INTO'), ('Hive', 'partition overwrite')]
    for i, (t, s) in enumerate(wri):
        d.node(f'w{i}', 628, 50 + i * 82, 156, 'serve', None, t, [s], mono=[0] if 'MERGE' in s else ())

    # hooks
    hk = [('Reconciliation', 'L1–L3 checks'), ('Audit log', 'run · rows · status'),
          ('Catalog tags', 'Lake Formation · Atlas'), ('Maintenance', 'compaction · expiry')]
    for i, (t, s) in enumerate(hk):
        d.node(f'h{i}', 828, 50 + i * 82, 184, 'gov', None, t, [s])

    # flows
    d.arrow([reg.b, dag.t], cls='ops anim', label='generates', label_at=(reg.cx, 158))
    d.arrow([dag.b, plan.t], cls='ops anim', label='runs', label_at=(dag.cx, 262))
    # planner -> extractor zone
    d.arrow([plan.r, (206, plan.cy), (206, 203), (z_ext.x + 10, 203)], cls='anim')
    d.arrow([(z_ext.x + z_ext.w, 203), (z_trn.x + 10, 203)])
    d.arrow([d['std'].b, d['hook'].t], cls='soft')
    d.arrow([(z_trn.x + z_trn.w, 203), (z_wri.x + 10, 203)])
    d.arrow([(z_wri.x + z_wri.w, 203), (z_hk.x + 10, 203)])
    d.label(z_ext.cx, 376, 'chosen per table')
    d.label(z_wri.cx, 376, 'chosen per table')
    d.label(z_hk.cx, 376, 'run in order')
    return d.render()


def recon():
    d = Diagram('fw-recon', 760, 268, 'Three-level reconciliation',
                'A source extract and the landed bronze table are compared at three levels: row counts, '
                'aggregate checksums per business date, and row-level hashes joined on the primary key. '
                'Every check writes to an audit table. If all checks pass, the batch is promoted from bronze to '
                'silver; if any fails, it is held and the exception is documented.')
    src = d.node('src', 16, 28, 128, 'source', 'Source', 'Extract', ['as of cut-off'])
    brz = d.node('brz', 16, 118, 128, 'bronze', 'Lake', 'Bronze table', ['just landed'])
    l1 = d.node('l1', 170, 46, 124, 'ingest', 'L1', 'Row counts', ['per table · date', 'cheap, always'])
    l2 = d.node('l2', 318, 46, 124, 'ingest', 'L2 · per date', 'Checksums', ['sum(amount)', 'sum(units)'], mono=[0, 1])
    l3 = d.node('l3', 466, 46, 124, 'ingest', 'L3', 'Row hashes', ['md5 per row', 'join on key'])
    ok = d.node('ok', 616, 16, 128, 'serve', 'All pass', 'Promote', ['bronze → silver'])
    bad = d.node('bad', 616, 110, 128, 'warn', 'Any fail', 'Hold batch', ['exception logged'])
    aud = d.node('aud', 170, 176, 420, 'ops', 'Results', 'recon_audit table',
                 ['table · date · level · expected · actual · status'], mono=[0])

    bus = 157
    d.arrow([src.r, (bus, src.cy)], head=False)
    d.arrow([brz.r, (bus, brz.cy)], head=False)
    d.arrow([(bus, src.cy), (bus, brz.cy)], head=False)
    d.arrow([(bus, l1.cy), l1.l])
    d.arrow([l1.r, l2.l])
    d.arrow([l2.r, l3.l])
    d.arrow([l3.r, (603, l3.cy), (603, ok.cy), ok.l])
    d.arrow([(603, l3.cy), (603, bad.cy), bad.l], cls='warn')
    for n in (l1, l2, l3):
        d.arrow([n.b, (n.cx, aud.y)], cls='soft')
    return d.render()


def migration():
    d = Diagram('fw-mig', 1040, 300, 'AI-assisted migration pipeline',
                'Legacy code is inventoried and parsed, translated with LLM assistance using dialect rules and '
                'worked examples, then passed through static checks and an automated data diff against legacy '
                'output before human review and deployment. Any failed check, failed diff or rejected review goes '
                'back to translation.')
    y, w, gap = 120, 148, 24
    specs = [
        ('inv', 'source', 'Discover', 'Inventory', ['parse legacy code', 'map dependencies', 'group by pattern']),
        ('tr', 'ingest', 'Translate', 'LLM-assisted', ['one unit at a time', 'target dialect', 'output is a draft']),
        ('st', 'silver', 'Verify', 'Static checks', ['parse / compile', 'lint · conventions']),
        ('df', 'silver', 'Verify', 'Data diff', ['vs legacy output', 'sample, then full', 'counts · hashes']),
        ('rv', 'gov', 'Approve', 'Human review', ['code + diff report', 'approve / reject']),
        ('dp', 'serve', 'Release', 'Deploy', ['Airflow-scheduled', 'cloud runtime']),
    ]
    xs = []
    for i, (k, cls, kick, t, subs) in enumerate(specs):
        x = 16 + i * (w + gap)
        xs.append(x)
        d.node(k, x, y, w, cls, kick, t, subs, h=106)
    rules = d.node('rules', xs[1], 16, w, 'ops', 'Context', 'Dialect rules', ['+ worked examples'])
    base = d.node('base', xs[3], 16, w, 'source', 'Baseline', 'Legacy output', ['same inputs'])
    for a, b in zip(specs, specs[1:]):
        d.arrow([d[a[0]].r, d[b[0]].l], cls='anim')
    d.arrow([rules.b, d['tr'].t], cls='ops soft')
    d.arrow([base.b, d['df'].t], cls='soft')
    # feedback loop
    ly = 262
    for k in ('st', 'df', 'rv'):
        d.arrow([d[k].b, (d[k].cx, ly)], cls='warn', head=False)
    d.arrow([(d['rv'].cx, ly), (d['tr'].cx, ly), d['tr'].b], cls='warn')
    d.label((d['tr'].cx + d['st'].cx) / 2, ly, 'fail → retranslate')
    for i, k in enumerate(['inv', 'tr', 'st', 'df', 'rv', 'dp'], start=1):
        b = d[k]
        d.step(b.x + b.w - 2, b.y + 2, i)
    return d.render()


if __name__ == '__main__':
    inject(PAGE, 'fw-ingest', ingestion())
    inject(PAGE, 'fw-recon', recon())
    inject(PAGE, 'fw-mig', migration())
    print('ok')
