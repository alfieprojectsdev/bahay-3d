"""Furniture pieces, built in local coordinates (origin at the centre of the footprint,
+y = the back of the piece). Each returns a geom.Rec; style keys pick materials and sizes."""
import math
from geom import Rec


def _chair(r, o, cx, cy, rot, seat, legs, back=None):
    c, s = math.cos(rot), math.sin(rot)
    tr = lambda x, y: (cx + c * x - s * y, cy + s * x + c * y)
    r.rbox(o, seat, cx, cy, 0.42, 0.42, rot, 0.43, 0.47)
    bx, by = tr(0, 0.19); r.rbox(o, back or seat, bx, by, 0.40, 0.04, rot, 0.47, 0.85)
    for x, y in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18)):
        lx, ly = tr(x, y); r.rbox(o, legs, lx, ly, 0.03, 0.03, rot, 0.0, 0.43)


def _legs4(r, o, w, d, h, mat, t=0.035):
    for x in (-w / 2 + t, w / 2 - t):
        for y in (-d / 2 + t, d / 2 - t):
            r.box(o, mat, x - t / 2, x + t / 2, y - t / 2, y + t / 2, 0, h)


def build(ftype, st):
    r = Rec(); o = 'f'
    fab = st.get('fabric', 'fabric_grey'); pil = st.get('pillow', 'pillow'); legs = st.get('legs', 'wood_light')
    if ftype == 'sofa':
        L = st.get('w', 1.8) / 2
        r.box(o, fab, -L, L, -0.425, 0.425, 0.10, 0.42)
        if st.get('chaise', True):
            r.box(o, fab, -L, -L + 0.65, -1.0, -0.425, 0.10, 0.42)
            r.box(o, fab, -L, -L + 0.10, -1.0, 0.22, 0.42, 0.62)
        else:
            r.box(o, fab, -L, -L + 0.12, -0.425, 0.22, 0.42, 0.62)
        r.box(o, fab, -L, L, 0.22, 0.425, 0.42, 0.85)
        r.box(o, fab, L - 0.12, L, -0.425, 0.22, 0.42, 0.62)
        r.box(o, pil, -L + 0.35, -L + 0.75, 0.12, 0.22, 0.42, 0.78); r.box(o, pil, L - 0.6, L - 0.2, 0.12, 0.22, 0.42, 0.78)
        lg = ((-L + 0.05, -0.95), (-L + 0.6, -0.95), (-L + 0.05, 0.37), (L - 0.05, 0.37), (L - 0.05, -0.37)) if st.get('chaise', True) \
            else ((-L + 0.05, -0.37), (L - 0.05, 0.37), (-L + 0.05, 0.37), (L - 0.05, -0.37))
        for x, y in lg:
            r.box(o, legs, x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0, 0.10)
    elif ftype == 'armchair':
        r.box(o, fab, -0.42, 0.42, -0.4, 0.4, 0.10, 0.42); r.box(o, fab, -0.42, 0.42, 0.22, 0.4, 0.42, 0.85)
        r.box(o, fab, -0.42, -0.3, -0.4, 0.22, 0.42, 0.62); r.box(o, fab, 0.3, 0.42, -0.4, 0.22, 0.42, 0.62)
        _legs4(r, o, 0.84, 0.8, 0.10, legs, 0.04)
    elif ftype == 'pouf':
        r.box(o, fab, -0.22, 0.22, -0.22, 0.22, 0.0, 0.40)
    elif ftype == 'rug':
        w, d = st.get('w', 1.6), st.get('d', 2.0)
        r.box(o, st.get('mat', 'rug'), -w / 2, w / 2, -d / 2, d / 2, 0.0, 0.012, uv='fitxy')
    elif ftype == 'side_tables':
        r.box(o, 'white_furn', -0.22, 0.22, -0.22, 0.22, 0.42, 0.45)
        r.box(o, 'white_furn', -0.22, -0.19, -0.22, 0.22, 0.0, 0.42); r.box(o, 'white_furn', 0.19, 0.22, -0.22, 0.22, 0.0, 0.42)
        r.box(o, 'white_furn', -0.15, 0.15, -0.28, 0.12, 0.32, 0.34)
    elif ftype == 'coffee_table':
        w, d = st.get('w', 0.9), st.get('d', 0.5)
        r.box(o, st.get('top', 'glass'), -w / 2, w / 2, -d / 2, d / 2, 0.42, 0.44)
        r.box(o, st.get('top', 'glass'), -w / 2, w / 2, -d / 2, d / 2, 0.12, 0.13)
        _legs4(r, o, w, d, 0.44, st.get('frame', 'black'), 0.025)
    elif ftype == 'tv_console':
        w = st.get('w', 1.2) / 2; fin = st.get('finish', 'white_furn')
        if st.get('wall_mount'):
            r.box(o, fin, -w, w, -0.18, 0.2, 0.35, 0.6)
            r.box(o, fin, -w, w, -0.08, 0.2, 1.55, 1.58)
        else:
            r.box(o, fin, -w, w, -0.2, 0.2, 0.05, 0.45)
        tz = 0.75 if st.get('wall_mount') else 0.52
        r.box(o, 'black', -0.45, 0.45, 0.12 if st.get('wall_mount') else 0.02, 0.16 if st.get('wall_mount') else 0.06, tz, tz + 0.5)
        if not st.get('wall_mount'): r.box(o, 'black', -0.1, 0.1, -0.05, 0.08, 0.45, 0.52)
    elif ftype == 'desk':
        w = st.get('w', 0.8); d = st.get('d', 0.45)
        r.box(o, st.get('top', 'wood_light'), -w / 2, w / 2, -d / 2, d / 2, 0.72, 0.75)
        if st.get('drawer'): r.box(o, st.get('top', 'wood_light'), -w / 2 + 0.02, w / 2 - 0.02, -d / 2 + 0.03, d / 2 - 0.03, 0.60, 0.72)
        _legs4(r, o, w, d, 0.72, legs)
    elif ftype == 'stool':
        r.cyl(o, st.get('seat', 'pink'), 0, 0, 0.16, st.get('h', 0.62), st.get('h', 0.62) + 0.04); _legs4(r, o, 0.26, 0.26, st.get('h', 0.62), legs)
    elif ftype == 'fridge':
        fin = st.get('finish', 'stainless')
        r.box(o, fin, -0.3, 0.3, -0.32, 0.32, 0.0, st.get('h', 1.6)); r.box(o, 'black', -0.29, 0.29, -0.325, -0.32, 1.04, 1.05)
    elif ftype == 'dining':
        r.cyl(o, 'white_furn', 0, 0, 0.45, 0.72, 0.75, 28); r.cyl(o, 'white_furn', 0, 0, 0.05, 0.03, 0.72); r.cyl(o, 'white_furn', 0, 0, 0.22, 0.0, 0.03)
        for a in (45, 135, 225, 315):
            q = math.radians(a)
            _chair(r, o, 0.62 * math.cos(q), 0.62 * math.sin(q), q + math.pi / 2, st.get('seat', 'white_furn'), legs)
    elif ftype == 'dining_rect':
        w, d = st.get('w', 0.75), st.get('d', 1.2)
        r.box(o, st.get('top', 'wood_dark'), -w / 2, w / 2, -d / 2, d / 2, 0.72, 0.75)
        _legs4(r, o, w, d, 0.72, st.get('frame', 'black'), 0.04)
        seat, back = st.get('seat', 'black'), st.get('back', None)
        for y in (-d / 4, d / 4):
            _chair(r, o, -w / 2 - 0.22, y, -math.pi / 2, seat, st.get('chair_legs', 'black'), back)
            _chair(r, o, w / 2 + 0.22, y, math.pi / 2, seat, st.get('chair_legs', 'black'), back)
    elif ftype == 'bed':
        wdt = st.get('w', 1.2); hw = wdt / 2
        r.box(o, 'wood', -hw, hw, -0.975, 0.95, 0.05, 0.30)
        r.box(o, 'bedding', -hw + 0.02, hw - 0.02, -0.95, 0.92, 0.30, 0.52)
        r.box(o, st.get('throw', 'pillow'), -hw + 0.01, hw - 0.01, -0.96, -0.55, 0.52, 0.535)
        for px in ((-hw / 2, hw / 2) if wdt > 1 else (0,)):
            r.box(o, 'bedding', px - 0.26, px + 0.26, 0.55, 0.85, 0.52, 0.64)
        r.box(o, st.get('head', 'white_furn'), -hw - 0.02, hw + 0.02, 0.92, 1.0, 0.0, 1.15)
    elif ftype == 'wardrobe':
        w = st.get('w', 1.2); d = st.get('d', 0.55); h = st.get('h', 2.0)
        r.box(o, st.get('finish', 'white_furn'), -w / 2, w / 2, -d / 2, d / 2, 0.0, h)
        r.box(o, 'steel', -0.02, 0.02, -d / 2 - 0.01, -d / 2, 0.9, 1.2)
    elif ftype == 'chair':
        f2 = st.get('fabric', 'teal')
        r.box(o, f2, -0.24, 0.24, -0.24, 0.24, 0.42, 0.48); r.box(o, f2, -0.24, 0.24, 0.18, 0.24, 0.48, 0.85)
        _legs4(r, o, 0.48, 0.48, 0.42, legs)
    else:
        raise ValueError('unknown furniture type ' + ftype)
    if st.get('flip'):
        pass
    return r


def flip_x(r):
    for it in r.items:
        if it['axis'] in ('z', 'y'):
            it['pts'] = [(-u, v) for u, v in it['pts']][::-1]
        else:
            it['a0'], it['a1'] = -it['a1'], -it['a0']
    return r
