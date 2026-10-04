"""Diagrams for pages/case-studies/realtime-propensity.html. Run: python3 tools/diagrams/zineone.py"""
import os
from dg import Diagram, inject

PAGE = os.path.join(os.path.dirname(__file__), '../../pages/case-studies/realtime-propensity.html')


def arch():
    d = Diagram('zo-arch', 1100, 492, 'Real-time purchase propensity architecture',
                'Online path: web and app events are produced to Amazon MSK topics keyed by session id, consumed by '
                'Spark Streaming on EMR, sessionized into a per-session feature vector and scored by the LightGBM '
                'early purchase propensity engine, which feeds the engagement decision. Offline path: MySQL changes '
                'are captured by AWS DMS into S3, exposed as Hive tables, combined with archived events into a '
                'training set and used to train the model artifact that the scoring engine loads. A reliability band '
                'covers offset commits, Spark checkpoints, topic retention, consumer lag and MSK broker management.')
    d.zone(16, 40, 1068, 132, 'Online path · while the session is live', 'ingest')
    d.zone(16, 196, 1068, 132, 'Offline path · CDC and training')
    d.zone(16, 344, 1068, 132, 'Reliability', 'ops')

    xs = [30, 208, 386, 564, 742, 920]
    W = 150
    y1, y2 = 66, 222

    # online path
    d.node('ev', xs[0], y1, W, 'source', 'Clickstream', 'Web / app events', ['page views · clicks', 'cart adds'])
    d.node('msk', xs[1], y1, W, 'ingest', 'Amazon MSK', 'Event topics', ['key: session_id', 'replay retention'], mono=[0])
    d.node('ss', xs[2], y1, W, 'ingest', 'Spark Streaming', 'Sessionize', ['EMR · micro-batch', 'state per session'])
    d.node('fv', xs[3], y1, W, 'silver', 'Features', 'Feature vector', ['views · dwell time', 'cart adds · recency'])
    d.node('epp', xs[4], y1, W, 'serve', 'EPP model', 'Scoring engine', ['LightGBM', 'propensity score'])
    d.node('act', xs[5], y1, W, 'serve', 'Decision', 'Engagement', ['choose an action', 'or do nothing'], solid=True)

    # offline path
    d.node('my', xs[0], y2, W, 'source', 'Source', 'MySQL', ['app & user data', 'binlog: ROW'], mono=[1])
    d.node('dms', xs[1], y2, W, 'ingest', 'CDC', 'AWS DMS', ['full load', '+ ongoing changes'])
    d.node('s3', xs[2], y2, W, 'bronze', 'Landing', 'S3 change files', ['op · commit ts', 'per-table folders'], mono=[0])
    d.node('hive', xs[3], y2, W, 'silver', 'Tables', 'Hive on S3', ['current state', '+ event history'])
    d.node('train', xs[4], y2, W, 'gold', 'Offline', 'Training set', ['same feature code', 'purchase labels'])
    d.node('model', xs[5], y2, W, 'gold', 'Model', 'Model training', ['LightGBM', 'versioned artifact'])

    # reliability band
    ox = [30, 243, 456, 669, 882]
    OW = 190
    y3 = 370
    d.node('off', ox[0], y3, OW, 'ops', 'Offsets', 'Commit after write', ['commitAsync per batch', 'per consumer group'])
    d.node('ckp', ox[1], y3, OW, 'ops', 'State', 'Spark checkpoints', ['session state', 'timeout ends sessions'])
    d.node('ret', ox[2], y3, OW, 'ops', 'Replay', 'Topic retention', ['sized for recovery', 'time-based, per topic'])
    d.node('lag', ox[3], y3, OW, 'ops', 'Health', 'Consumer lag', ['per partition', 'alert when it grows'])
    d.node('brk', ox[4], y3, OW, 'ops', 'Cluster', 'MSK brokers', ['partitions · storage', 'replication · ISR'])

    # online flow
    for a, b in zip(['ev', 'msk', 'ss', 'fv', 'epp'], ['msk', 'ss', 'fv', 'epp', 'act']):
        d.arrow([d[a].r, d[b].l])
    # offline flow
    for a, b in zip(['my', 'dms', 's3', 'hive', 'train'], ['dms', 's3', 'hive', 'train', 'model']):
        d.arrow([d[a].r, d[b].l])

    ch = 184  # channel between the two rows
    m, s3 = d['msk'], d['s3']
    ax = m.x + W * 0.6
    d.arrow([(ax, m.y + m.h), (ax, ch), (s3.x + 34, ch), (s3.x + 34, s3.y)], cls='soft',
            label='event archive', label_at=((ax + s3.x + 34) / 2, ch))
    fv, tr = d['fv'], d['train']
    d.arrow([(fv.x + 126, fv.y + fv.h), (fv.x + 126, ch), (tr.x + 28, ch), (tr.x + 28, tr.y)], cls='soft', head=False)
    d.label((fv.x + 126 + tr.x + 28) / 2, ch, 'same code')
    mo, ep = d['model'], d['epp']
    d.arrow([(mo.x + 70, mo.y), (mo.x + 70, ch), (ep.x + 88, ch), (ep.x + 88, ep.y + ep.h)],
            label='model artifact', label_at=((mo.x + 70 + ep.x + 88) / 2, ch))

    for n, k in enumerate(['msk', 'ss', 'fv', 'epp', 'dms', 'hive', 'model', 'off'], start=1):
        b = d[k]
        d.step(b.x + b.w - 2, b.y + 2, n)
    return d.render()


def partitions():
    d = Diagram('zo-kafka', 820, 380, 'Kafka partitioning and consumer group',
                'Events keyed by session id are hashed to one of four partitions, so each session stays ordered in '
                'one partition. A Spark Streaming consumer group reads them with one task per partition per batch. '
                'Scores are written first with an idempotent upsert, and only then are the batch offsets committed '
                'to the consumer offsets topic. A crash before the commit replays the batch.')
    d.zone(12, 16, 170, 350, 'Producers', 'source')
    d.zone(206, 16, 262, 350, 'Topic · 4 partitions', 'ingest')
    d.zone(492, 16, 316, 350, 'Consumer group · Spark job', 'serve')

    prod = d.node('prod', 24, 92, 146, 'source', 'Producer', 'Site events', ['key = session_id', 'murmur2(key) % N'],
                  mono=[0, 1])
    d.node('order', 24, 262, 146, 'source', 'Guarantee', 'Order per key', ['within a partition', 'none across them'])

    rows = [('P0', 'A1  E1  A2  A3'), ('P1', 'B1  B2  B3'), ('P2', 'C1  F1  C2'), ('P3', 'D1  D2')]
    cys = []
    for i, (p, recs) in enumerate(rows):
        y = 52 + i * 46
        cys.append(y + 17)
        d.raw(f'<g class="dg-node ingest"><rect x="220" y="{y}" width="234" height="34" rx="8"/>'
              f'<text class="dg-t dg-m" x="234" y="{y + 21}" style="font-size:12px">{p}</text>'
              f'<text class="dg-s dg-m" x="270" y="{y + 21}">{recs}</text>'
              '</g>', layer='nodes')
    oy = 290
    d.raw(f'<g class="dg-node ops"><rect x="220" y="{oy}" width="234" height="34" rx="8"/>'
          f'<text class="dg-s dg-m" x="234" y="{oy + 21}">__consumer_offsets</text>'
          f'<text class="dg-k" x="442" y="{oy + 21}" text-anchor="end">group</text></g>', layer='nodes')

    ex1 = d.node('ex1', 506, 46, 132, 'ingest', 'Executor', 'Tasks P0 · P1', ['1 task each', 'per batch'])
    ex2 = d.node('ex2', 506, 150, 132, 'ingest', 'Executor', 'Tasks P2 · P3', ['1 task each', 'per batch'])
    drv = d.node('drv', 668, 46, 128, 'ingest', 'Driver', 'Offset ranges', ['planned per batch', '[from, until)'], mono=[1])
    out = d.node('out', 668, 150, 128, 'serve', 'Output', 'Write scores', ['upsert per session', 'newer offset wins'])
    com = d.node('com', 506, 262, 290, 'serve', 'After the write', 'Commit offsets',
                 ['commitAsync(offsetRanges)', 'crash before this: batch replays'], mono=[0], solid=True)

    bus = 194
    d.arrow([prod.r, (bus, prod.cy)], head=False)
    d.arrow([(bus, cys[0]), (bus, cys[-1])], head=False)
    for cy in cys:
        d.arrow([(bus, cy), (220, cy)])
    for cy in cys[:2]:
        d.arrow([(454, cy), (ex1.x, cy)])
    for cy in cys[2:]:
        d.arrow([(454, cy), (ex2.x, cy)])
    d.arrow([drv.l, ex1.r], cls='soft')
    d.arrow([(ex1.x + ex1.w, ex2.cy), out.l])
    d.arrow([out.b, (out.cx, com.y)])
    d.arrow([(com.x, oy + 17), (454, oy + 17)])
    d.step(out.x + out.w - 2, out.y + 2, 1)
    d.step(com.x + com.w - 2, com.y + 2, 2)
    return d.render()


if __name__ == '__main__':
    inject(PAGE, 'zo-arch', arch())
    inject(PAGE, 'zo-kafka', partitions())
    print('ok')
