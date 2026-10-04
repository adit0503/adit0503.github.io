"""Tiny SVG diagram builder for the portfolio's architecture diagrams.

All colours come from CSS classes in css/architecture.css, so diagrams follow
light/dark theme automatically.

Usage:
    d = Diagram('kotak', 1100, 560, 'Title', 'Long description')
    d.zone(16, 40, 170, 300, 'Source', 'source')
    d.node('ora', 30, 120, 142, 'source', 'Oracle', 'Oracle OLTP', ['folios', 'NAV'], mono=[1])
    d.arrow([d['ora'].r, d['gg'].l])
    print(d.render())
"""
from html import escape

LINE = 16  # sub-line height


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def l(self): return (self.x, self.y + self.h / 2)
    @property
    def r(self): return (self.x + self.w, self.y + self.h / 2)
    @property
    def t(self): return (self.x + self.w / 2, self.y)
    @property
    def b(self): return (self.x + self.w / 2, self.y + self.h)
    @property
    def cx(self): return self.x + self.w / 2
    @property
    def cy(self): return self.y + self.h / 2

    def at(self, side, frac=0.5):
        """Point on a side: side in l/r/t/b, frac along it (0..1)."""
        if side == 'l': return (self.x, self.y + self.h * frac)
        if side == 'r': return (self.x + self.w, self.y + self.h * frac)
        if side == 't': return (self.x + self.w * frac, self.y)
        if side == 'b': return (self.x + self.w * frac, self.y + self.h)
        raise ValueError(side)


def node_height(kicker, subs):
    h = 14  # top pad
    if kicker: h += 14
    h += 20  # title
    h += LINE * len(subs)
    return h + 10


class Diagram:
    def __init__(self, pid, w, h, title, desc):
        self.pid, self.w, self.h = pid, w, h
        self.title, self.desc = title, desc
        self.layers = {'zones': [], 'flows': [], 'nodes': [], 'top': []}
        self.boxes = {}

    def __getitem__(self, k):
        return self.boxes[k]

    # ---- primitives ----
    def zone(self, x, y, w, h, label, cls='', label_right=False):
        lx = x + w - 14 if label_right else x + 14
        anchor = ' text-anchor="end"' if label_right else ''
        self.layers['zones'].append(
            f'<g class="dg-zone {cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>'
            f'<text class="dg-k" x="{lx}" y="{y + 22}"{anchor}>{escape(label)}</text></g>')
        return Box(x, y, w, h)

    def node(self, key, x, y, w, cls, kicker, title, subs=(), mono=(), h=None, solid=False):
        subs = list(subs)
        nh = h or node_height(kicker, subs)
        parts = [f'<g class="dg-node {cls}{" solid" if solid else ""}">',
                 f'<rect x="{x}" y="{y}" width="{w}" height="{nh}" rx="10"/>']
        ty = y + 14
        if kicker:
            ty += 10
            parts.append(f'<text class="dg-k" x="{x + 12}" y="{ty}">{escape(kicker)}</text>')
            ty += 4
        ty += 16
        parts.append(f'<text class="dg-t" x="{x + 12}" y="{ty}">{escape(title)}</text>')
        for i, s in enumerate(subs):
            ty += LINE
            mcls = ' dg-m' if i in mono else ''
            parts.append(f'<text class="dg-s{mcls}" x="{x + 12}" y="{ty}">{escape(s)}</text>')
        parts.append('</g>')
        self.layers['nodes'].append(''.join(parts))
        b = Box(x, y, w, nh)
        if key:
            self.boxes[key] = b
        return b

    def arrow(self, pts, cls='anim', head=True, label=None, label_at=None, both=False):
        """pts: list of (x,y). Orthogonal segments recommended."""
        d = 'M ' + ' L '.join(f'{px:g} {py:g}' for px, py in pts)
        kind = next((k for k in ('soft', 'gov', 'ops', 'warn') if k in cls.split()), 'main')
        m = f' marker-end="url(#{self.pid}-{kind})"' if head else ''
        if both:
            m += f' marker-start="url(#{self.pid}-{kind})"'
        self.layers['flows'].append(f'<path class="dg-flow {cls}" d="{d}"{m}/>')
        if label:
            lx, ly = label_at or self._mid(pts)
            self.label(lx, ly, label)

    def label(self, x, y, text, anchor='middle'):
        w = len(text) * 6.4 + 12
        rx = x - w / 2 if anchor == 'middle' else (x - 6 if anchor == 'start' else x - w + 6)
        self.layers['top'].append(
            f'<rect class="dg-label-bg" x="{rx:g}" y="{y - 11:g}" width="{w:g}" height="16" rx="4"/>'
            f'<text class="dg-label" x="{x:g}" y="{y + 1:g}" text-anchor="{anchor}">{escape(text)}</text>')

    def step(self, x, y, n):
        self.layers['top'].append(
            f'<g class="dg-step"><circle cx="{x}" cy="{y}" r="11"/>'
            f'<text x="{x}" y="{y + 4}" text-anchor="middle">{n}</text></g>')

    def text(self, x, y, s, cls='dg-s', anchor='start'):
        self.layers['top'].append(
            f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}">{escape(s)}</text>')

    def raw(self, markup, layer='top'):
        self.layers[layer].append(markup)

    @staticmethod
    def _mid(pts):
        # midpoint of the longest segment
        best, bl = None, -1
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            ln = abs(x2 - x1) + abs(y2 - y1)
            if ln > bl:
                bl, best = ln, ((x1 + x2) / 2, (y1 + y2) / 2)
        return best

    def render(self):
        p = self.pid
        markers = ''.join(
            f'<marker id="{p}-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="dg-arrowhead{"" if k == "main" else " " + k}"/></marker>'
            for k in ('main', 'soft', 'gov', 'ops', 'warn'))
        body = '\n'.join(self.layers['zones'] + self.layers['flows'] + self.layers['nodes'] + self.layers['top'])
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="{p}-title {p}-desc" '
                f'xmlns="http://www.w3.org/2000/svg">\n'
                f'<title id="{p}-title">{escape(self.title)}</title>\n'
                f'<desc id="{p}-desc">{escape(self.desc)}</desc>\n'
                f'<defs>{markers}</defs>\n{body}\n</svg>')


def inject(path, marker, svg):
    """Replace <!--DG:marker--> ... <!--/DG:marker--> (or a bare <!--DG:marker-->) in file."""
    import re
    src = open(path).read()
    start, end = f'<!--DG:{marker}-->', f'<!--/DG:{marker}-->'
    block = f'{start}\n{svg}\n{end}'
    if end in src:
        src = re.sub(re.escape(start) + r'.*?' + re.escape(end), lambda m: block, src, flags=re.S)
    elif start in src:
        src = src.replace(start, block)
    else:
        raise SystemExit(f'marker {marker} not found in {path}')
    open(path, 'w').write(src)
