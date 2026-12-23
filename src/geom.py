"""Unit-description helpers: a recorder for loose geometry, wall helpers, and transforms
(mirror, shift, compose) so one unit type can be reused for end units and pairs.

A unit is a dict U with these keys (all metres, x across, y to the rear, z up):
  SLUG, TITLE, SUBTITLE, WIDTH, LOT(x0,x1,y0,y1)
  GZ, SL0, SL1, SFF, CEIL, PARA            heights
  WALLS    [dict(id, level, axis, c, a0, a1, t, z0, z1, ops, mat, src, name)]
  GABLES   [dict(id, name, x0, x1, pts[(y,z)])]           walls with sloped tops
  SLABS    [(id, level, mat, x0, x1, y0, y1, z0, z1, kind, name)]
  ROOFS    [dict(id, name, x0, x1, pts[(y,z)])]           sloped roof sheets
  ROOMS    [dict(id, name, level, z, h, poly)]
  STAIRS   [dict(id, steps[(kind, poly, ztop, solid)], opening(x0,x1,y0,y1))]
  FURNITURE[dict(id, label, level, x, y, rot, type, style, flip)]
  FIXTURES {obj_name: label}
  REC      [dict(obj, mat, pts, axis, a0, a1, uv)]        everything else, as prisms
  DIMS     [(label, p0, p1, src)]
  CAMERAS  [dict(name, loc, target, lens, hide, sun)]
"""
import copy, math


# ------------------------------------------------------------------ recorder
class Rec:
    def __init__(self):
        self.items = []

    def prism(self, obj, mat, pts, axis, a0, a1, uv='m'):
        self.items.append(dict(obj=obj, mat=mat, pts=[tuple(p) for p in pts], axis=axis, a0=a0, a1=a1, uv=uv))

    def box(self, obj, mat, x0, x1, y0, y1, z0, z1, uv='m'):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
            return
        self.prism(obj, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'z', z0, z1, uv)

    def rbox(self, obj, mat, cx, cy, w, d, rot, z0, z1):
        c, s = math.cos(rot), math.sin(rot)
        pts = [(cx + c * x - s * y, cy + s * x + c * y) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
        self.prism(obj, mat, pts, 'z', z0, z1)

    def cyl(self, obj, mat, cx, cy, r, z0, z1, n=20):
        self.prism(obj, mat, [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)], 'z', z0, z1)

    def wbox(self, obj, mat, axis, a0, a1, c0, c1, z0, z1):
        if axis == 'x': self.box(obj, mat, a0, a1, c0, c1, z0, z1)
        else: self.box(obj, mat, c0, c1, a0, a1, z0, z1)

    def slope(self, obj, mat, ya, za, yb, zb, x0, x1, th):
        self.prism(obj, mat, [(ya, za), (yb, zb), (yb, zb + th), (ya, za + th)], 'x', x0, x1)


def wall_pieces(rec, level, mat, axis, c, a0, a1, t, z0, z1, ops):
    obj = f'{level}_{mat}'
    cur = a0
    for op in sorted(ops, key=lambda o: o['s0']):
        rec.wbox(obj, mat, axis, cur, op['s0'], c - t / 2, c + t / 2, z0, z1)
        rec.wbox(obj, mat, axis, op['s0'], op['s1'], c - t / 2, c + t / 2, z0, op['zb'])
        rec.wbox(obj, mat, axis, op['s0'], op['s1'], c - t / 2, c + t / 2, op['zt'], z1)
        cur = op['s1']
    rec.wbox(obj, mat, axis, cur, a1, c - t / 2, c + t / 2, z0, z1)


def window_geom(rec, level, axis, c, op):
    s0, s1, zb, zt, kind = op['s0'], op['s1'], op['zb'], op['zt'], op['kind']
    fw, fd = 0.05, 0.07
    def B(mat, a0, a1, z0, z1, d0=-fd / 2, d1=fd / 2):
        rec.wbox(f'{level}_{mat}', mat, axis, a0, a1, c + d0, c + d1, z0, z1)
    B('alu', s0, s1, zb, zb + fw); B('alu', s0, s1, zt - fw, zt)
    B('alu', s0, s0 + fw, zb + fw, zt - fw); B('alu', s1 - fw, s1, zb + fw, zt - fw)
    if kind == 'slide':
        m = (s0 + s1) / 2
        B('alu', m - 0.02, m + 0.02, zb + fw, zt - fw)
        B('glass', s0 + fw, m - 0.02, zb + fw, zt - fw, -0.016, -0.008)
        B('glass', m + 0.02, s1 - fw, zb + fw, zt - fw, 0.008, 0.016)
    elif kind == 'jal':
        z = zb + fw; i = 0
        while z + 0.09 <= zt - fw + 1e-6:
            off = 0.01 if i % 2 else -0.01
            B('glass', s0 + fw, s1 - fw, z + 0.005, z + 0.095, off - 0.004, off + 0.004)
            z += 0.1; i += 1
        B('alu', s0 + fw, s1 - fw, (zb + zt) / 2 - 0.01, (zb + zt) / 2 + 0.01, -0.012, 0.012)
    else:
        B('glass', s0 + fw, s1 - fw, zb + fw, zt - fw, -0.004, 0.004)
        B('alu', s0 + fw, s1 - fw, (zb + zt) / 2 - 0.015, (zb + zt) / 2 + 0.015)
    B('trim', s0 - 0.03, s1 + 0.03, zb - 0.03, zb, -0.11, 0.11)


def door_geom(rec, level, axis, c, t, op):
    s0, s1, zb, zt = op['s0'], op['s1'], op['zb'], op['zt']
    mat = 'door_steel' if op['kind'] == 'steel' else 'door_pvc'
    jm = 'steel' if op['kind'] == 'steel' else 'trim'
    for a, b, z0 in ((s0, s0 + 0.04, zb), (s1 - 0.04, s1, zb), (s0, s1, zt - 0.04)):
        rec.wbox(f'{level}_{jm}', jm, axis, a, b, c - t / 2 - 0.005, c + t / 2 + 0.005, z0, zt)
    sh, so = (s0 + 0.04, s1 - 0.04) if op['hinge'] == 's0' else (s1 - 0.04, s0 + 0.04)
    w = abs(so - sh); sgn = 1 if so > sh else -1; a = math.radians(op['ang']); th = 0.04
    if axis == 'x':
        H = (sh, c); d0 = (sgn, 0); nrm = (0, op['side'])
    else:
        H = (c, sh); d0 = (0, sgn); nrm = (op['side'], 0)
    d = (math.cos(a) * d0[0] + math.sin(a) * nrm[0], math.cos(a) * d0[1] + math.sin(a) * nrm[1])
    p = (-d[1] * th / 2, d[0] * th / 2)
    pts = [(H[0] + p[0], H[1] + p[1]), (H[0] + d[0] * w + p[0], H[1] + d[1] * w + p[1]),
           (H[0] + d[0] * w - p[0], H[1] + d[1] * w - p[1]), (H[0] - p[0], H[1] - p[1])]
    rec.prism(f'{level}_{mat}', mat, pts, 'z', zb + 0.01, zt - 0.04)
    hx, hy = H[0] + d[0] * (w - 0.08), H[1] + d[1] * (w - 0.08)
    rec.box(f'{level}_steel', 'steel', hx - 0.03, hx + 0.03, hy - 0.06, hy + 0.06, zb + 0.95, zb + 1.0)


def wall_geometry(U):
    """All geometry that follows from WALLS, GABLES, SLABS, ROOFS and STAIRS treads."""
    rec = Rec()
    for w in U['WALLS']:
        wall_pieces(rec, w['level'], w['mat'], w['axis'], w['c'], w['a0'], w['a1'], w['t'], w['z0'], w['z1'], w['ops'])
        for op in w['ops']:
            if op['type'] == 'window': window_geom(rec, w['level'], w['axis'], w['c'], op)
            else: door_geom(rec, w['level'], w['axis'], w['c'], w['t'], op)
    for g in U['GABLES']:
        rec.prism('ROOF_wall', 'wall', g['pts'], 'x', g['x0'], g['x1'])
    for (sid, level, mat, x0, x1, y0, y1, z0, z1, kind, name) in U['SLABS']:
        rec.box(f'{level}_{mat}', mat, x0, x1, y0, y1, z0, z1)
    for r in U['ROOFS']:
        rec.prism('ROOF_roof', 'roof', r['pts'], 'x', r['x0'], r['x1'])
    for st in U['STAIRS']:
        for kind, poly, ztop, solid in st['steps']:
            if solid:
                rec.prism('GF_stair', 'stair_conc', poly, 'z', 0.0, ztop - 0.03)
                rec.prism('GF_stair', 'wood', poly, 'z', ztop - 0.03, ztop)
            else:
                rec.prism('GF_stair', 'wood', poly, 'z', ztop - 0.045, ztop)
    return rec.items


# ------------------------------------------------------------------ walls and openings as data
def W(id, level, axis, c, a0, a1, t, z0, z1, ops=(), mat='wall', src='DRAWING', name=''):
    return dict(id=id, level=level, axis=axis, c=c, a0=a0, a1=a1, t=t, z0=z0, z1=z1, ops=list(ops), mat=mat, src=src, name=name)

def win(s0, s1, zb, zt, kind='slide', src='BROCHURE'):
    return dict(type='window', kind=kind, s0=s0, s1=s1, zb=zb, zt=zt, src=src)

def door(s0, s1, zb, zt, kind='pvc', hinge='s0', side=1, ang=0, src='BROCHURE'):
    return dict(type='door', kind=kind, s0=s0, s1=s1, zb=zb, zt=zt, hinge=hinge, side=side, ang=ang, src=src)

def F(id, label, level, x, y, rot, type=None, flip=False, **style):
    return dict(id=id, label=label, level=level, x=x, y=y, rot=rot, type=type or id, style=style, flip=flip)


# ------------------------------------------------------------------ transforms
def transform(U, mirror=False, dx=0.0, tag=None):
    """Mirror about the unit's centre line (x -> WIDTH - x) and/or shift by dx.
    tag prefixes ids so two copies can sit in one model."""
    U = copy.deepcopy(U)
    Wd = U['WIDTH']
    fx = (lambda x: Wd - x + dx) if mirror else (lambda x: x + dx)
    pre = (tag + '-') if tag else ''

    def rng(a, b):
        a2, b2 = fx(a), fx(b)
        return (min(a2, b2), max(a2, b2))

    for w in U['WALLS']:
        w['id'] = pre + w['id']
        if w['axis'] == 'x':
            w['a0'], w['a1'] = rng(w['a0'], w['a1'])
            for o in w['ops']:
                o['s0'], o['s1'] = rng(o['s0'], o['s1'])
                if mirror and o['type'] == 'door':
                    o['hinge'] = 's1' if o['hinge'] == 's0' else 's0'
        else:
            w['c'] = fx(w['c'])
            if mirror:
                for o in w['ops']:
                    if o['type'] == 'door': o['side'] = -o['side']
    for g in U['GABLES'] + U['ROOFS']:
        g['id'] = pre + g['id']
        g['x0'], g['x1'] = rng(g['x0'], g['x1'])
    U['SLABS'] = [(pre + s[0], s[1], s[2], *rng(s[3], s[4]), *s[5:]) for s in U['SLABS']]
    for r in U['ROOMS']:
        r['id'] = pre + r['id']
        if tag: r['name'] = f"{r['name']} ({tag})"
        r['poly'] = [(fx(x), y) for x, y in r['poly']]
        if mirror: r['poly'] = r['poly'][::-1]
        if 'label_at' in r: r['label_at'] = (fx(r['label_at'][0]), r['label_at'][1])
    for st in U['STAIRS']:
        st['id'] = pre + st['id']
        st['steps'] = [(k, [(fx(x), y) for x, y in (poly[::-1] if mirror else poly)], z, s) for k, poly, z, s in st['steps']]
        x0, x1, y0, y1 = st['opening']
        st['opening'] = (*rng(x0, x1), y0, y1)
    for f in U['FURNITURE']:
        f['id'] = pre + f['id']
        if tag: f['label'] = f"{f['label']} ({tag})"
        f['x'] = fx(f['x'])
        if mirror:
            f['rot'] = -f['rot']; f['flip'] = not f['flip']
    ren = (lambda n: n.replace('FIX_GF_', f'FIX_GF_{tag}_').replace('FIX_SF_', f'FIX_SF_{tag}_')) if tag else (lambda n: n)
    U['FIXTURES'] = {ren(k): v for k, v in U['FIXTURES'].items()}
    U['FOOTPRINTS'] = {ren(k): [(*rng(a, b), c, d) for a, b, c, d in v] for k, v in U.get('FOOTPRINTS', {}).items()}
    for it in U['REC']:
        it['obj'] = ren(it['obj'])
        if it['axis'] in ('z', 'y'):
            it['pts'] = [(fx(u), v) for u, v in it['pts']]
            if mirror: it['pts'] = it['pts'][::-1]
        else:
            it['a0'], it['a1'] = rng(it['a0'], it['a1'])
        if mirror and it['uv'] == 'fitxz':
            it['uv'] = 'fitxz_flip'
    U['DIMS'] = [(l, (fx(a[0]), a[1], a[2]), (fx(b[0]), b[1], b[2]), s) for l, a, b, s in U['DIMS']]
    for c in U['CAMERAS']:
        c['loc'] = (fx(c['loc'][0]), *c['loc'][1:]); c['target'] = (fx(c['target'][0]), *c['target'][1:])
        if mirror: c['sun'] = (c['sun'][0], c['sun'][1], -c['sun'][2])
    lx0, lx1 = rng(U['LOT'][0], U['LOT'][1]); U['LOT'] = (lx0, lx1, U['LOT'][2], U['LOT'][3])
    return U


def drop(U, walls=(), rec_prefix=(), rooms=()):
    U['WALLS'] = [w for w in U['WALLS'] if w['id'] not in walls]
    U['GABLES'] = [g for g in U['GABLES'] if g['id'] not in walls]
    U['REC'] = [it for it in U['REC'] if not any(it['obj'].startswith(p) for p in rec_prefix)]
    U['ROOMS'] = [r for r in U['ROOMS'] if r['id'] not in rooms]
    return U


def compose(parts, **over):
    """Merge transformed units into one model. Cameras come from `over` or the first part."""
    U = copy.deepcopy(parts[0])
    for P in parts[1:]:
        for k in ('WALLS', 'GABLES', 'SLABS', 'ROOFS', 'ROOMS', 'STAIRS', 'FURNITURE', 'REC', 'DIMS'):
            U[k] = U[k] + copy.deepcopy(P[k])
        U['FIXTURES'] = {**U['FIXTURES'], **P['FIXTURES']}
        U['FOOTPRINTS'] = {**U.get('FOOTPRINTS', {}), **P.get('FOOTPRINTS', {})}
    xs = [p['LOT'][0] for p in parts] + [p['LOT'][1] for p in parts]
    U['LOT'] = (min(xs), max(xs), U['LOT'][2], U['LOT'][3])
    U.update(over)
    return U


def roof_prism(id, name, x0, x1, y0, y1, zfun, th=0.05):
    return dict(id=id, name=name, x0=x0, x1=x1, pts=[(y0, zfun(y0)), (y1, zfun(y1)), (y1, zfun(y1) + th), (y0, zfun(y0) + th)])


def winders(P, lo, side_x):
    """Three 30-degree winders in the square corner [lo..P] (a square-corner stair turn)."""
    out = []
    def bnd(th):
        dx, dy = math.cos(th), math.sin(th)
        ts = []
        if abs(dy) > 1e-9: ts.append((lo[1] - P[1]) / dy)
        if abs(dx) > 1e-9: ts.append((lo[0] - P[0]) / dx)
        t = min(v for v in ts if v > 1e-9)
        return (P[0] + dx * t, P[1] + dy * t)
    for k in range(3):
        a, b = 270 - 30 * k, 270 - 30 * (k + 1)
        pts = [P, bnd(math.radians(a))]
        if a > 225 > b: pts.append(lo)
        pts.append(bnd(math.radians(b)))
        out.append(pts)
    return out
