"""2D floor plans as DXF (metres). Ground floor at the origin, second floor drawn 8 m to the right.
Layers: WALLS, WINDOWS, DOORS, STAIRS, FIXTURES, FURNITURE, ROOMS, DIMS_DRAWING, DIMS_SCALED, NOTES."""
import math
import ezdxf
from ezdxf import units


def export_dxf(path, U, OBJ):
    title = U['TITLE']
    SX = U['WIDTH'] + 4.0   # second floor drawn to the right of the ground floor
    doc = ezdxf.new('R2010', setup=True)
    doc.units = units.M
    doc.header['$INSUNITS'] = 6
    msp = doc.modelspace()
    for name, color in (('WALLS', 7), ('WINDOWS', 4), ('DOORS', 3), ('STAIRS', 2), ('FIXTURES', 8),
                        ('FURNITURE', 9), ('ROOMS', 5), ('DIMS_DRAWING', 1), ('DIMS_SCALED', 30), ('NOTES', 7)):
        doc.layers.add(name, color=color)
    dimstyle = doc.dimstyles.duplicate_entry('EZ_M_100_H25_CM', 'UNIT_M') if 'EZ_M_100_H25_CM' in doc.dimstyles else None
    OFF = {'GF': 0.0, 'SITE': 0.0, 'SF': SX}

    def rect(lay, ox, x0, x1, y0, y1):
        msp.add_lwpolyline([(ox + x0, y0), (ox + x1, y0), (ox + x1, y1), (ox + x0, y1)], close=True, dxfattribs={'layer': lay})

    def text(lay, ox, x, y, s, h=0.12):
        msp.add_text(s, height=h, dxfattribs={'layer': lay}).set_placement((ox + x, y), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)

    for w in U['WALLS']:
        if w['level'] not in OFF or (w['level'] != 'SITE' and w['z1'] - w['z0'] < 0.5):
            continue
        ox = OFF[w['level']]
        c, t = w['c'], w['t']
        cuts = sorted([(o['s0'], o['s1'], o) for o in w['ops']], key=lambda q: q[0])
        cur = w['a0']
        pieces = []
        for s0, s1, o in cuts:
            pieces.append((cur, s0)); cur = s1
        pieces.append((cur, w['a1']))
        for a, b in pieces:
            if b - a < 1e-4:
                continue
            if w['axis'] == 'x':
                rect('WALLS', ox, a, b, c - t / 2, c + t / 2)
                h = msp.add_hatch(color=8, dxfattribs={'layer': 'WALLS'}); h.paths.add_polyline_path([(ox + a, c - t / 2), (ox + b, c - t / 2), (ox + b, c + t / 2), (ox + a, c + t / 2)])
            else:
                rect('WALLS', ox, c - t / 2, c + t / 2, a, b)
                h = msp.add_hatch(color=8, dxfattribs={'layer': 'WALLS'}); h.paths.add_polyline_path([(ox + c - t / 2, a), (ox + c + t / 2, a), (ox + c + t / 2, b), (ox + c - t / 2, b)])
        for s0, s1, o in cuts:
            if o['type'] == 'window':
                for d in (-t / 4, t / 4, 0):
                    p0, p1 = ((s0, c + d), (s1, c + d)) if w['axis'] == 'x' else ((c + d, s0), (c + d, s1))
                    msp.add_line((ox + p0[0], p0[1]), (ox + p1[0], p1[1]), dxfattribs={'layer': 'WINDOWS'})
            else:
                hinge = s0 if o['hinge'] == 's0' else s1
                other = s1 if o['hinge'] == 's0' else s0
                r = abs(other - hinge)
                if w['axis'] == 'x':
                    H = (hinge, c); a_closed = 0 if other > hinge else 180; a_open = 90 * o['side']
                else:
                    H = (c, hinge); a_closed = 90 if other > hinge else 270; a_open = 0 if o['side'] > 0 else 180
                ang = math.radians(a_open)
                msp.add_line((ox + H[0], H[1]), (ox + H[0] + r * math.cos(ang), H[1] + r * math.sin(ang)), dxfattribs={'layer': 'DOORS'})
                s, e = sorted((a_closed, a_open % 360))
                if e - s > 180: s, e = e, s + 360
                msp.add_arc((ox + H[0], H[1]), r, s, e, dxfattribs={'layer': 'DOORS'})

    for stair in U['STAIRS']:
        for kind, poly, ztop, solid in stair['steps']:
            msp.add_lwpolyline([(x, y) for x, y in poly], close=True, dxfattribs={'layer': 'STAIRS'})
        p0 = stair['steps'][0][1]
        text('STAIRS', 0, sum(p[0] for p in p0) / len(p0), sum(p[1] for p in p0) / len(p0), 'UP', 0.1)
        x0, x1, y0, y1 = stair['opening']
        rect('STAIRS', SX, x0, x1, y0, y1)
        msp.add_line((SX + x0, y0), (SX + x1, y1), dxfattribs={'layer': 'STAIRS'})
        text('STAIRS', SX, (x0 + x1) / 2, (y0 + y1) / 2 + 0.3, 'DN', 0.1)

    # furniture and fixture footprints (bounding box in each item's own axes)
    for name, g in OBJ.items():
        if not (name.startswith('FURN_') or name.startswith('FIX_')) or not g['v']:
            continue
        ox = SX if '_SF_' in name else 0.0
        lay = 'FURNITURE' if name.startswith('FURN_') else 'FIXTURES'
        xs = [v[0] for v in g['v']]; ys = [v[1] for v in g['v']]
        X, Y, _ = g['loc']; r = g['rot']; cr, sr = math.cos(r), math.sin(r)
        pts = [(X + cr * x - sr * y, Y + sr * x + cr * y) for x, y in ((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)))]
        if name in U.get('FOOTPRINTS', {}):
            for x0, x1, y0, y1 in U['FOOTPRINTS'][name]: rect(lay, 0, x0, x1, y0, y1)
            continue
        msp.add_lwpolyline([(ox + x, y) for x, y in pts], close=True, dxfattribs={'layer': lay})

    def area(poly):
        return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2
    for rm in U['ROOMS']:
        ox = OFF.get(rm['level'], 0.0)
        cx = sum(p[0] for p in rm['poly']) / len(rm['poly']); cy = sum(p[1] for p in rm['poly']) / len(rm['poly'])
        if 'label_at' in rm: cx, cy = rm['label_at']
        if rm['h'] <= 0: continue
        text('ROOMS', ox, cx, cy, rm['name'], 0.13)
        text('ROOMS', ox, cx, cy - 0.2, f"{area(rm['poly']):.2f} sqm", 0.1)

    for label, p0, p1, src in U['DIMS']:
        if p0[0] == p1[0] and p0[1] == p1[1]:
            continue  # vertical (height) dimensions are listed in the notes
        ox = SX if p0[2] > 2 else 0.0
        lay = 'DIMS_DRAWING' if src == 'DRAWING' else 'DIMS_SCALED'
        a = (ox + p0[0], p0[1]); b = (ox + p1[0], p1[1])
        ang = 0 if abs(p1[1] - p0[1]) < 1e-6 else 90
        base = (a[0], a[1]) if ang == 0 else (a[0], a[1])
        d = msp.add_linear_dim(base=base, p1=a, p2=b, angle=ang, dimstyle='EZDXF', override={'dimtxt': 0.12, 'dimasz': 0.08, 'dimexe': 0.05, 'dimexo': 0.02, 'dimdec': 2, 'dimgap': 0.03, 'dimlfac': 1.0},
                               text=('<>' if src == 'DRAWING' else '~<>'), dxfattribs={'layer': lay})
        d.render()

    notes = [f'{title}. Units: metres. Left: ground floor. Right: second floor.',
             U.get('DXF_NOTE', 'Generated by bahay-3d.'),
             'Layer DIMS_DRAWING: printed on the dimensioned drawing. Layer DIMS_SCALED (~): scaled from the brochure.',
             f'Assumed, not on any drawing: floor to floor {U['SFF']:.2f}, 2nd floor ceiling {U['CEIL'] - U['SFF']:.2f} clear, window sills and heads, roof slope ~5 deg.',
             'Verify all dimensions on site before construction.']
    for i, s in enumerate(notes):
        msp.add_text(s, height=0.12, dxfattribs={'layer': 'NOTES'}).set_placement((-0.5, -5.2 - i * 0.22))
    ly1 = U['LOT'][3]
    text('NOTES', 0, U['WIDTH'] / 2, ly1 + 0.9, 'GROUND FLOOR', 0.2)
    text('NOTES', SX, U['WIDTH'] / 2, ly1 + 0.9, 'SECOND FLOOR', 0.2)
    doc.saveas(path)
    return path
