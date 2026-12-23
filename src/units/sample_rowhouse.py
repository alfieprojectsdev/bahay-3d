"""Sample row house: a made-up two-storey unit so the engine runs end to end.

It is not any real developer's model. Every number here is invented for the example, so the
source tags below only show how tagging works:
  DRAWING  - would be read off a dimensioned plan
  BROCHURE - would be scaled from a sales brochure plan (about +/- 0.10 m)
  ASSUMED  - a typical value, not on any drawing

Units: metres. Origin: front-left corner of the unit at ground-floor finished floor level.
  x across the unit (0 = left party wall centre line, 5.00 = right), y to the rear
  (0 = front wall centre line), z up (0 = ground floor finished floor).

Layout: living room at the front, a straight stair along the right party wall, kitchen and
dining at the rear left, toilet and bath at the rear right. Upstairs: front bedroom, rear
bedroom and a second toilet and bath stacked over the first.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from geom import Rec, W, win, door, F, wall_pieces, roof_prism

GZ, SL0, SL1, SFF, CEIL, PARA = -0.15, 2.63, 2.78, 2.80, 5.25, 6.05   # ASSUMED heights
R = SFF / 16                                                              # 16 risers
WD, DP, YARD, BACK = 5.0, 7.0, 3.00, 1.50     # width, depth, front yard, rear yard
SX = 4.10                                     # stair inner edge (stair runs x SX..WD)
STAIR_Y0, TREAD = 1.00, 0.25                  # first riser line, tread depth
STAIR_Y1 = STAIR_Y0 + 15 * TREAD              # 4.75, top riser line
KX, TBY = 3.20, 5.00                          # kitchen / T&B wall line, GF T&B front wall
SFY = 3.40                                    # 2nd floor bedroom split
STBY = 5.20                                   # 2nd floor T&B front wall


def roof_z(y):      # long-span roof underside, falls to the rear (ASSUMED)
    return 5.95 - 0.09 * (y + 0.30)


def unit():
    F_ = SFF
    t2 = 0.075
    WALLS = [
        # ground floor
        W('GF-W01', 'GF', 'y', 0.0, -t2, DP + t2, 0.15, GZ, SL0, name='Left party wall'),
        W('GF-W02', 'GF', 'y', WD, -t2, DP + t2, 0.15, GZ, SL0, name='Right party wall'),
        W('GF-W03', 'GF', 'x', 0.0, t2, WD - t2, 0.15, GZ, SL0, name='Front wall', ops=[
            win(0.40, 2.20, 0.90, 2.10, src='DRAWING'),
            door(2.80, 3.70, 0.0, 2.10, kind='steel', hinge='s0', side=1, ang=0, src='DRAWING')]),
        W('GF-W04', 'GF', 'x', DP, t2, WD - t2, 0.15, GZ, SL0, name='Rear wall', ops=[
            win(0.90, 1.70, 1.20, 2.10, kind='jal'),
            door(2.20, 3.00, 0.0, 2.10, kind='steel', hinge='s1', side=1, ang=0),
            win(4.20, 4.70, 1.70, 2.10, kind='awn')]),
        W('GF-W05', 'GF', 'y', KX, TBY - t2, DP - t2, 0.10, GZ, SL0, name='Kitchen / T&B wall'),
        W('GF-W06', 'GF', 'x', TBY, KX + 0.05, WD - t2, 0.10, GZ, SL0, name='T&B front wall', ops=[
            door(3.40, 4.05, 0.0, 2.10, hinge='s0', side=1, ang=70)]),
        # second floor
        W('SF-W01', 'SF', 'y', 0.0, -t2, DP + t2, 0.15, SL0, CEIL, name='Left party wall'),
        W('SF-W02', 'SF', 'y', WD, -t2, DP + t2, 0.15, SL0, CEIL, name='Right party wall'),
        W('SF-W03', 'SF', 'x', 0.0, t2, WD - t2, 0.15, SL0, CEIL, name='Front wall', ops=[
            win(0.60, 2.40, F_ + 0.90, F_ + 2.10, src='DRAWING'), win(4.25, 4.75, F_ + 1.10, F_ + 2.00)]),
        W('SF-W04', 'SF', 'x', DP, t2, WD - t2, 0.15, SL0, CEIL, name='Rear wall', ops=[
            win(0.80, 2.20, F_ + 0.90, F_ + 2.10, kind='jal'), win(4.20, 4.70, F_ + 1.70, F_ + 2.10, kind='awn')]),
        W('SF-W05', 'SF', 'x', SFY, t2, 4.05, 0.10, SL0, CEIL, src='BROCHURE', name='Bedroom 1 rear wall'),
        W('SF-W06', 'SF', 'y', 4.0, 0.075, SFY + 0.05, 0.10, SL0, CEIL, src='BROCHURE', name='Bedroom 1 / hall wall', ops=[
            door(2.55, 3.30, F_, F_ + 2.10, hinge='s1', side=-1, ang=75)]),
        W('SF-W07', 'SF', 'y', KX, SFY + 0.05, DP - t2, 0.10, SL0, CEIL, src='BROCHURE', name='Bedroom 2 / hall wall', ops=[
            door(4.30, 5.05, F_, F_ + 2.10, hinge='s0', side=-1, ang=75)]),
        W('SF-W08', 'SF', 'x', STBY, KX + 0.05, WD - t2, 0.10, SL0, CEIL, src='BROCHURE', name='T&B front wall', ops=[
            door(3.35, 3.95, F_, F_ + 2.10, hinge='s0', side=1, ang=70)]),
        # above the ceiling
        W('RF-W01', 'ROOF', 'x', 0.0, t2, WD - t2, 0.15, CEIL, PARA, src='ASSUMED', name='Front parapet'),
        W('RF-W02', 'ROOF', 'x', DP, t2, WD - t2, 0.15, CEIL, roof_z(DP), src='ASSUMED', name='Rear wall above ceiling'),
        # site
        W('ST-W01', 'SITE', 'y', 0.0, -YARD, -t2, 0.12, GZ, 1.05, src='ASSUMED', name='Front yard wall, left'),
        W('ST-W02', 'SITE', 'y', WD, -YARD, -t2, 0.12, GZ, 1.05, src='ASSUMED', name='Front yard wall, right'),
        W('ST-W03', 'SITE', 'x', -YARD + 0.06, 0.06, 0.40, 0.15, GZ, 1.25, src='ASSUMED', name='Gate pier, left'),
        W('ST-W04', 'SITE', 'x', -YARD + 0.06, WD - 0.40, WD - 0.06, 0.15, GZ, 1.25, src='ASSUMED', name='Gate pier, right'),
        W('ST-W05', 'SITE', 'x', DP + BACK, -t2, WD + t2, 0.15, GZ, 2.00, src='ASSUMED', name='Rear yard wall'),
        W('ST-W06', 'SITE', 'y', 0.0, DP + t2, DP + BACK, 0.15, GZ, 2.00, src='ASSUMED', name='Rear yard wall, left'),
        W('ST-W07', 'SITE', 'y', WD, DP + t2, DP + BACK, 0.15, GZ, 2.00, src='ASSUMED', name='Rear yard wall, right'),
    ]
    GABLES = [
        dict(id='RF-W03', name='Left party wall above ceiling', x0=-t2, x1=t2,
             pts=[(-t2, CEIL), (DP + t2, CEIL), (DP + t2, roof_z(DP + t2) + 0.17), (-t2, roof_z(-t2) + 0.17)]),
        dict(id='RF-W04', name='Right party wall above ceiling', x0=WD - t2, x1=WD + t2,
             pts=[(-t2, CEIL), (DP + t2, CEIL), (DP + t2, roof_z(DP + t2) + 0.17), (-t2, roof_z(-t2) + 0.17)]),
    ]
    SLABS = [
        ('GF-F01', 'GF', 'planks', t2, WD - t2, t2, SFY, GZ, 0.0, 'FLOOR', 'Living floor'),
        ('GF-F02', 'GF', 'tile', t2, KX - 0.05, SFY, DP - t2, GZ, 0.0, 'FLOOR', 'Kitchen and dining floor'),
        ('GF-F03', 'GF', 'planks', KX - 0.05, WD - t2, SFY, TBY - 0.05, GZ, 0.0, 'FLOOR', 'Stair hall floor'),
        ('GF-F04', 'GF', 'tile', KX + 0.05, WD - t2, TBY + 0.05, DP - t2, GZ, -0.03, 'FLOOR', 'T&B floor'),
        ('SF-S01', 'SF', 'ceil', -0.07, WD + 0.07, -0.07, 1.60, SL0, SL1, 'FLOOR', '2nd floor slab, front'),
        ('SF-S02', 'SF', 'ceil', -0.07, SX, 1.60, STAIR_Y1, SL0, SL1, 'FLOOR', '2nd floor slab beside stair'),
        ('SF-S03', 'SF', 'ceil', -0.07, WD + 0.07, STAIR_Y1, DP + 0.07, SL0, SL1, 'FLOOR', '2nd floor slab, rear'),
        ('SF-F01', 'SF', 'planks', t2, WD - t2, t2, 1.60, SL1, SFF, 'FLOOR', 'Bedroom 1 floor, front'),
        ('SF-F02', 'SF', 'planks', t2, SX, 1.60, STAIR_Y1, SL1, SFF, 'FLOOR', 'Bedroom 1 and hall floor'),
        ('SF-F03', 'SF', 'planks', t2, KX - 0.05, STAIR_Y1, DP - t2, SL1, SFF, 'FLOOR', 'Bedroom 2 floor'),
        ('SF-F04', 'SF', 'planks', KX - 0.05, WD - t2, STAIR_Y1, STBY - 0.05, SL1, SFF, 'FLOOR', 'Landing floor'),
        ('SF-F05', 'SF', 'tile', KX + 0.05, WD - t2, STBY + 0.05, DP - t2, SL1, SFF - 0.03, 'FLOOR', '2nd floor T&B floor'),
        ('RF-C01', 'ROOF', 'ceil', t2, WD - t2, t2, DP - t2, CEIL, CEIL + 0.02, 'CEILING', 'Ceiling boards'),
    ]
    ROOFS = [roof_prism('RF-R01', 'Long-span roof', -t2, WD + t2, -0.30, DP + 0.40, roof_z)]
    ROOMS = [
        dict(id='living', name='Living room', level='GF', z=0.0, h=SL0, poly=[(0, 0), (WD, 0), (WD, SFY), (0, SFY)]),
        dict(id='kitchen', name='Kitchen and dining', level='GF', z=0.0, h=SL0, poly=[(0, SFY), (KX, SFY), (KX, DP), (0, DP)]),
        dict(id='stair_hall', name='Stair hall', level='GF', z=0.0, h=SL0, poly=[(KX, SFY), (WD, SFY), (WD, TBY), (KX, TBY)]),
        dict(id='tb', name='Toilet and bath', level='GF', z=-0.03, h=SL0 + 0.03, poly=[(KX, TBY), (WD, TBY), (WD, DP), (KX, DP)]),
        dict(id='front_yard', name='Front yard / parking', level='SITE', z=GZ, h=0, poly=[(0, -YARD), (WD, -YARD), (WD, 0), (0, 0)]),
        dict(id='rear_yard', name='Rear yard / service area', level='SITE', z=GZ, h=0, poly=[(0, DP), (WD, DP), (WD, DP + BACK), (0, DP + BACK)]),
        dict(id='br1', name='Bedroom 1', level='SF', z=SFF, h=CEIL - SFF, poly=[(0, 0), (4.0, 0), (4.0, SFY), (0, SFY)]),
        dict(id='hall', name='Stair and hall', level='SF', z=SFF, h=CEIL - SFF, label_at=(3.65, 4.30),
             poly=[(4.0, 0), (WD, 0), (WD, STBY), (KX, STBY), (KX, SFY), (4.0, SFY)]),
        dict(id='br2', name='Bedroom 2', level='SF', z=SFF, h=CEIL - SFF, poly=[(0, SFY), (KX, SFY), (KX, DP), (0, DP)]),
        dict(id='tb2', name='Toilet and bath, 2nd floor', level='SF', z=SFF - 0.03, h=CEIL - SFF + 0.03, poly=[(KX, STBY), (WD, STBY), (WD, DP), (KX, DP)]),
    ]
    steps = []
    for j in range(1, 16):
        y0 = STAIR_Y0 + TREAD * (j - 1); y1 = y0 + TREAD
        if j <= 3:
            steps.append(('step', [(SX, y0), (WD - t2, y0), (WD - t2, y1), (SX, y1)], j * R, True))
        else:
            steps.append(('tread', [(SX, y0 - 0.03), (WD - t2, y0 - 0.03), (WD - t2, y1), (SX, y1)], j * R, False))
    STAIRS = [dict(id='stair', steps=steps, opening=(SX, WD - t2, 1.60, STAIR_Y1))]

    FURNITURE = [
        F('sofa', 'Sofa', 'GF', 1.60, 2.80, 180, fabric='fabric_beige', chaise=False, w=2.0),
        F('rug', 'Rug', 'GF', 1.60, 1.75, 90, w=1.4, d=2.0, mat='rug_grey'),
        F('coffee_table', 'Coffee table', 'GF', 1.60, 1.80, 0),
        F('tv_console', 'TV console', 'GF', 1.60, 0.35, 0, w=1.4),
        F('armchair', 'Armchair', 'GF', 3.30, 1.40, -90, fabric='fabric_olive'),
        F('dining', 'Dining set', 'GF', 1.60, 5.80, 0, type='dining_rect'),
        F('fridge', 'Refrigerator', 'GF', 2.80, 3.80, 180),
        F('bed_br1', 'Double bed', 'SF', 1.70, 1.20, 0, type='bed', w=1.5),
        F('wardrobe_br1', 'Wardrobe', 'SF', 3.35, 2.40, -90, type='wardrobe', w=1.2),
        F('desk_br1', 'Desk', 'SF', 0.40, 2.80, 90, type='desk'),
        F('bed_br2', 'Single bed', 'SF', 0.55, 5.60, 0, type='bed', w=0.9),
        F('wardrobe_br2', 'Wardrobe', 'SF', 2.85, 6.40, -90, type='wardrobe', w=0.9),
        F('chair_br2', 'Chair', 'SF', 2.40, 4.00, 180, type='chair'),
    ]

    rec = Rec()
    # painted front: an accent band across the facade at the 2nd floor slab
    rec.wbox('GF_paint_slate', 'paint_slate', 'x', -t2, WD + t2, -0.0835, -0.0755, SL0, SL1)
    front_sf = next(w for w in WALLS if w['id'] == 'SF-W03')
    wall_pieces(rec, 'SF', 'paint_teal', 'x', -0.0795, -t2, 2.80, 0.008, SL1, CEIL, front_sf['ops'])
    rec.wbox('ROOF_trim', 'trim', 'x', -t2, WD + t2, -0.18, -t2, PARA - 0.12, PARA)
    rec.prism('ROOF_trim', 'trim', [(DP + 0.30, roof_z(DP + 0.30) - 0.08), (DP + 0.40, roof_z(DP + 0.40) - 0.08),
                                    (DP + 0.40, roof_z(DP + 0.40) + 0.06), (DP + 0.30, roof_z(DP + 0.30) + 0.06)], 'x', -t2, WD + t2)
    # front door canopy
    rec.box('SF_concrete', 'concrete', 2.60, 3.90, -0.90, -t2, 2.35, 2.45)
    # stair stringer and handrail on the open (left) side
    rec.slope('GF_stair', 'steel', STAIR_Y0 + 3 * TREAD, 3 * R - 0.25, STAIR_Y1, 15 * R - 0.2, SX - 0.02, SX + 0.02, 0.2)
    for k, off in enumerate((0.9, 0.55)):
        rec.slope('GF_stair', 'steel', STAIR_Y0, R + off, STAIR_Y1, 15 * R + off, SX - 0.015, SX + 0.015, 0.035 if k == 0 else 0.02)
    rec.box('GF_stair', 'steel', SX - 0.02, SX + 0.02, STAIR_Y0 - 0.02, STAIR_Y0 + 0.02, 0.0, R + 0.94)
    for y in (STAIR_Y1 - 0.02, ):
        rec.box('GF_stair', 'steel', SX - 0.02, SX + 0.02, y, y + 0.04, 15 * R - 0.2, 15 * R + 0.94)
    # 2nd floor guard rail along the stair opening
    for (z0, z1) in ((SFF + 0.92, SFF + 0.96), (SFF + 0.50, SFF + 0.52)):
        rec.box('SF_steel', 'steel', SX - 0.015, SX + 0.015, 1.60, STAIR_Y1, z0, z1)
    yy = 1.60
    while yy <= STAIR_Y1 + 1e-6:
        rec.box('SF_steel', 'steel', SX - 0.012, SX + 0.012, yy - 0.012, yy + 0.012, SFF, SFF + 0.96); yy += 0.79
    # kitchen counter along the left wall
    k = 'FIX_GF_kitchen'
    rec.box(k, 'cabinet', t2, 0.675, 4.30, DP - t2, 0.0, 0.82); rec.box(k, 'counter', t2, 0.69, 4.30, DP - t2, 0.82, 0.86)
    rec.box(k, 'stainless', 0.15, 0.60, 5.20, 5.70, 0.80, 0.862); rec.box(k, 'black', 0.12, 0.62, 6.10, 6.65, 0.86, 0.875)
    rec.box(k, 'cabinet', t2, 0.425, 4.30, DP - t2, 1.45, 2.15)
    # ground floor T&B
    rec.box('FIX_GF_wc', 'porcelain', 4.30, 4.75, DP - 0.25, DP - t2, 0.40, 0.80); rec.cyl('FIX_GF_wc', 'porcelain', 4.525, DP - 0.48, 0.19, -0.03, 0.40)
    rec.box('FIX_GF_lavatory', 'porcelain', KX + 0.10, KX + 0.55, 5.90, 6.35, 0.72, 0.86)
    rec.box('FIX_GF_lavatory', 'mirror', KX + 0.055, KX + 0.065, 5.90, 6.35, 1.10, 1.70)
    rec.box('FIX_GF_shower', 'glass', KX + 0.05, 4.00, 6.40, 6.42, -0.03, 1.90)
    # 2nd floor T&B (stacked over the first)
    rec.box('FIX_SF_wc', 'porcelain', 4.30, 4.75, DP - 0.25, DP - t2, F_ + 0.37, F_ + 0.77); rec.cyl('FIX_SF_wc', 'porcelain', 4.525, DP - 0.48, 0.19, F_ - 0.03, F_ + 0.37)
    rec.box('FIX_SF_lavatory', 'porcelain', KX + 0.10, KX + 0.55, 6.00, 6.45, F_ + 0.72, F_ + 0.86)
    for (lv, z0) in (('GF', -0.03), ('SF', F_ - 0.03)):
        for (x0, x1, y0, y1) in [(KX + 0.05, KX + 0.058, TBY + 0.05, DP - t2), (KX + 0.05, WD - t2, DP - t2 - 0.008, DP - t2),
                                 (WD - t2 - 0.008, WD - t2, TBY + 0.05, DP - t2)]:
            rec.box(f'{lv}_tile', 'tile', x0, x1, y0, y1, z0, z0 + 1.5)
    FIXTURES = {'FIX_GF_kitchen': 'Kitchen counter', 'FIX_GF_wc': 'Water closet', 'FIX_GF_lavatory': 'Lavatory',
                'FIX_GF_shower': 'Shower', 'FIX_SF_wc': 'Water closet, 2nd floor', 'FIX_SF_lavatory': 'Lavatory, 2nd floor',
                'GF_stair': 'Stairs'}
    gate(rec, 'SITE', 0.40, WD - 0.40, -YARD + 0.06)
    rec.box('SITE_paving', 'paving', 0.06, WD - 0.06, -YARD, -t2, GZ - 0.05, GZ)
    rec.box('SITE_paving', 'paving', t2, WD - t2, DP + t2, DP + BACK - t2, GZ - 0.05, GZ)
    neighbour(rec, 'L', -WD, 0.0, ROOFS)
    neighbour(rec, 'R', WD, 2 * WD, ROOFS)

    DIMS = [
        ('5.00', (0, -0.6, 0), (WD, -0.6, 0), 'DRAWING'),
        ('3.40', (WD + 0.6, 0, 0), (WD + 0.6, SFY, 0), 'DRAWING'),
        ('3.60', (WD + 0.6, SFY, 0), (WD + 0.6, DP, 0), 'DRAWING'),
        ('3.20', (0, DP + 0.4, 0), (KX, DP + 0.4, 0), 'DRAWING'),
        ('1.80', (KX, DP + 0.4, 0), (WD, DP + 0.4, 0), 'DRAWING'),
        ('~3.00 front yard', (-0.6, -YARD, 0), (-0.6, 0, 0), 'BROCHURE'),
        ('~4.00', (0, -0.9, SFF), (4.0, -0.9, SFF), 'BROCHURE'),
        ('~3.40', (WD + 0.6, 0, SFF), (WD + 0.6, SFY, SFF), 'BROCHURE'),
        ('2.80 floor to floor (assumed)', (-0.6, -1.2, 0), (-0.6, -1.2, SFF), 'ASSUMED'),
        ('2.45 ceiling (assumed)', (-0.6, -1.2, SFF), (-0.6, -1.2, CEIL), 'ASSUMED'),
    ]
    CAMERAS = [
        dict(name='1-front-exterior', loc=(7.4, -11.5, 1.9), target=(2.5, -0.5, 2.9), lens=32, hide=[], sun=(48, 0, -38)),
        dict(name='2-ground-floor', loc=(6.8, -2.8, 10.4), target=(2.2, 3.2, 0.0), lens=26, hide=['SF_', 'ROOF_', 'NB_', 'FURN_SF', 'FIX_SF'], sun=(28, 0, -25)),
        dict(name='3-second-floor', loc=(3.2, -2.6, 14.6), target=(2.5, 2.9, 2.8), lens=30, hide=['ROOF_', 'NB_'], sun=(28, 0, 30)),
    ]
    return dict(SLUG='sample-rowhouse', TITLE='Sample row house',
                SUBTITLE='5.00 × 7.00 m two-storey row house, 2 bedrooms, 2 baths (made-up example)',
                WIDTH=WD, LOT=(0.0, WD, -YARD, DP + BACK), GZ=GZ, SL0=SL0, SL1=SL1, SFF=SFF, CEIL=CEIL, PARA=PARA,
                WALLS=WALLS, GABLES=GABLES, SLABS=SLABS, ROOFS=ROOFS, ROOMS=ROOMS, STAIRS=STAIRS,
                FURNITURE=FURNITURE, FIXTURES=FIXTURES,
                FOOTPRINTS={'FIX_GF_kitchen': [(t2, 0.675, 4.30, DP - t2)]},
                DXF_NOTE='Sample row house: a made-up example, not a real developer model.',
                REC=rec.items, DIMS=DIMS, CAMERAS=CAMERAS)


def gate(rec, level, x0, x1, y):
    """Two-leaf steel gate with vertical bars."""
    n = f'{level}_steel'
    mid = (x0 + x1) / 2
    for a, b in ((x0, mid - 0.01), (mid + 0.01, x1)):
        rec.box(n, 'steel', a, b, y - 0.02, y + 0.02, GZ + 0.05, GZ + 0.09)
        rec.box(n, 'steel', a, b, y - 0.02, y + 0.02, 1.0, 1.04)
        rec.box(n, 'steel', a, a + 0.04, y - 0.02, y + 0.02, GZ + 0.05, 1.04)
        rec.box(n, 'steel', b - 0.04, b, y - 0.02, y + 0.02, GZ + 0.05, 1.04)
        xx = a + 0.12
        while xx < b - 0.08:
            rec.box(n, 'steel', xx - 0.01, xx + 0.01, y - 0.012, y + 0.012, GZ + 0.09, 1.0); xx += 0.11


def neighbour(rec, tag, x0, x1, ROOFS):
    """Plain massing of the next unit in the row, for context only."""
    L = f'NB_{tag}'
    a, b = x0 + 0.075, x1 - 0.075
    rec.box(f'{L}_wall', 'wall', a, b, -0.07, DP + 0.07, GZ, SL1)
    rec.box(f'{L}_paint_grey', 'paint_grey', a, b, -0.07, DP + 0.07, SL1, CEIL)
    rec.box(f'{L}_wall', 'wall', a, b, -0.07, 0.07, CEIL, PARA)
    rec.box(f'{L}_glass_dark', 'glass_dark', a + 0.35, a + 2.15, -0.08, -0.07, 0.9, 2.1)
    rec.box(f'{L}_door_steel', 'door_steel', a + 2.75, a + 3.65, -0.08, -0.07, 0.0, 2.1)
    rec.box(f'{L}_glass_dark', 'glass_dark', a + 0.55, a + 2.35, -0.08, -0.07, SFF + 0.9, SFF + 2.1)
    for r in ROOFS:
        rec.prism(f'{L}_roof', 'roof', r['pts'], 'x', x0, x1)
    rec.box(f'{L}_paving', 'paving', a, b, -YARD, -0.075, GZ - 0.05, GZ)
    gate(rec, L, a + 0.35, b - 0.35, -YARD + 0.06)
