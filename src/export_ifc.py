"""IFC4 export of a unit (metres): storeys, walls with openings, doors, windows, slabs,
roof, stair, spaces with floor areas, fixtures and furniture. Each element carries a
Pset 'Unit_Provenance' saying whether its size came from the drawing, the brochure or an assumption."""
import math
import numpy as np
import ifcopenshell
from ifcopenshell.api import run


def M(x, y, z, rot=0.0):
    m = np.eye(4)
    c, s = math.cos(rot), math.sin(rot)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    m[:3, 3] = [x, y, z]
    return m


def prism_mesh(pts, z0, z1):
    n = len(pts)
    v = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return v, f


def area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2


def export_ifc(path, U, OBJ):
    unit_name = U['TITLE']
    f = run('project.create_file', version='IFC4')
    proj = run('root.create_entity', f, ifc_class='IfcProject', name=unit_name)
    units = [run('unit.add_si_unit', f, unit_type=t) for t in ('LENGTHUNIT', 'AREAUNIT', 'VOLUMEUNIT')]
    run('unit.assign_unit', f, units=units)
    ctx = run('context.add_context', f, context_type='Model')
    body = run('context.add_context', f, context_type='Model', context_identifier='Body', target_view='MODEL_VIEW', parent=ctx)

    site = run('root.create_entity', f, ifc_class='IfcSite', name='Lot')
    bld = run('root.create_entity', f, ifc_class='IfcBuilding', name=unit_name)
    run('aggregate.assign_object', f, relating_object=proj, products=[site])
    run('aggregate.assign_object', f, relating_object=site, products=[bld])
    storeys = {}
    for key, name, elev in (('GF', 'Ground floor', 0.0), ('SF', 'Second floor', U['SFF']), ('ROOF', 'Roof', U['CEIL'])):
        st = run('root.create_entity', f, ifc_class='IfcBuildingStorey', name=name)
        run('attribute.edit_attributes', f, product=st, attributes={'Elevation': elev})
        run('geometry.edit_object_placement', f, product=st, matrix=M(0, 0, elev))
        run('aggregate.assign_object', f, relating_object=bld, products=[st])
        storeys[key] = st
    storeys['SITE'] = storeys['GF']

    def prov(e, src, extra=None):
        ps = run('pset.add_pset', f, product=e, name='Unit_Provenance')
        props = {'Source': src}
        props.update(extra or {})
        run('pset.edit_pset', f, pset=ps, properties=props)

    def place(e, level, m):
        run('geometry.edit_object_placement', f, product=e, matrix=m)
        run('spatial.assign_container', f, relating_structure=storeys[level], products=[e])

    def mesh_entity(cls, name, level, items, m=None, ptype=None, src='ASSUMED'):
        e = run('root.create_entity', f, ifc_class=cls, name=name, **({'predefined_type': ptype} if ptype else {}))
        vv, ff = [], []
        for v, fc in items:
            b = len(vv)
            vv += [list(map(float, p)) for p in v]
            ff += [[i + b for i in t] for t in fc]
        rep = run('geometry.add_mesh_representation', f, context=body, vertices=[vv], faces=[ff])
        run('geometry.assign_representation', f, product=e, representation=rep)
        place(e, level, m if m is not None else np.eye(4))
        prov(e, src)
        return e

    # walls with openings
    for w in U['WALLS']:
        L, H, t = w['a1'] - w['a0'], w['z1'] - w['z0'], w['t']
        e = run('root.create_entity', f, ifc_class='IfcWall', name=f"{w['id']} {w['name']}")
        rep = run('geometry.add_wall_representation', f, context=body, length=L, height=H, thickness=t)
        run('geometry.assign_representation', f, product=e, representation=rep)
        m = M(w['a0'], w['c'] - t / 2, w['z0']) if w['axis'] == 'x' else M(w['c'] + t / 2, w['a0'], w['z0'], math.pi / 2)
        place(e, w['level'], m)
        prov(e, w['src'], {'Thickness_m': t})
        for op in w['ops']:
            ow, oh = op['s1'] - op['s0'], op['zt'] - op['zb']
            o = run('root.create_entity', f, ifc_class='IfcOpeningElement', name=f"Opening in {w['id']}")
            r = run('geometry.add_wall_representation', f, context=body, length=ow, height=oh, thickness=t + 0.1)
            run('geometry.assign_representation', f, product=o, representation=r)
            om = M(op['s0'], w['c'] - t / 2 - 0.05, op['zb']) if w['axis'] == 'x' else M(w['c'] + t / 2 + 0.05, op['s0'], op['zb'], math.pi / 2)
            run('geometry.edit_object_placement', f, product=o, matrix=om)
            run('feature.add_feature', f, feature=o, element=e)
            cls = 'IfcWindow' if op['type'] == 'window' else 'IfcDoor'
            label = {'slide': 'Sliding window', 'jal': 'Jalousie window', 'awn': 'Awning window',
                     'steel': 'Steel door', 'pvc': 'PVC flush door'}.get(op['kind'], op['kind'])
            fe = run('root.create_entity', f, ifc_class=cls, name=f"{label} in {w['id']}",
                     predefined_type='WINDOW' if cls == 'IfcWindow' else 'DOOR')
            r = run('geometry.add_wall_representation', f, context=body, length=ow, height=oh, thickness=0.05)
            run('geometry.assign_representation', f, product=fe, representation=r)
            run('attribute.edit_attributes', f, product=fe, attributes={'OverallWidth': ow, 'OverallHeight': oh})
            fm = M(op['s0'], w['c'] - 0.025, op['zb']) if w['axis'] == 'x' else M(w['c'] + 0.025, op['s0'], op['zb'], math.pi / 2)
            place(fe, w['level'], fm)
            run('feature.add_filling', f, opening=o, element=fe)
            prov(fe, op['src'])

    for g in U['GABLES']:
        pts = g['pts']
        v = [(g['x0'], y, z) for y, z in pts] + [(g['x1'], y, z) for y, z in pts]
        n = len(pts)
        fc = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mesh_entity('IfcWall', f"{g['id']} {g['name']}", 'ROOF', [(v, fc)])

    # slabs and coverings
    for (sid, level, mat, x0, x1, y0, y1, z0, z1, kind, name) in U['SLABS']:
        item = prism_mesh([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
        if kind == 'CEILING':
            mesh_entity('IfcCovering', f'{sid} {name}', level, [item], ptype='CEILING')
        elif mat in ('planks', 'tile') and level == 'SF':
            mesh_entity('IfcCovering', f'{sid} {name}', level, [item], ptype='FLOORING', src='BROCHURE')
        else:
            pt = 'BASESLAB' if level == 'GF' else ('ROOF' if kind == 'ROOF' else 'FLOOR')
            mesh_entity('IfcSlab', f'{sid} {name}', 'GF' if level == 'GF' else 'SF', [item], ptype=pt,
                        src='DRAWING' if level == 'GF' else 'BROCHURE')
    roof = run('root.create_entity', f, ifc_class='IfcRoof', name='Long-span roof', predefined_type='SHED_ROOF')
    run('spatial.assign_container', f, relating_structure=storeys['ROOF'], products=[roof])
    parts = []
    for r in U['ROOFS']:
        pts = r['pts']
        v = [(r['x0'], y, z) for y, z in pts] + [(r['x1'], y, z) for y, z in pts]
        fc = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
        e = run('root.create_entity', f, ifc_class='IfcSlab', name=f"{r['id']} {r['name']}", predefined_type='ROOF')
        rep = run('geometry.add_mesh_representation', f, context=body, vertices=[[list(p) for p in v]], faces=[[list(t) for t in fc]])
        run('geometry.assign_representation', f, product=e, representation=rep)
        run('geometry.edit_object_placement', f, product=e, matrix=np.eye(4))
        prov(e, 'ASSUMED')
        parts.append(e)
    run('aggregate.assign_object', f, relating_object=roof, products=parts)

    # stair
    for stair in U['STAIRS']:
        items = []
        for kind, poly, ztop, solid in stair['steps']:
            items.append(prism_mesh(poly, 0.0 if solid else ztop - 0.045, ztop))
        mesh_entity('IfcStair', f"Stair {stair['id']}, {len(stair['steps']) + 1} risers", 'GF', items,
                    ptype='WINDING_STAIR', src=stair.get('src', 'DRAWING'))

    # spaces with floor areas
    for rm in U['ROOMS']:
        if rm['h'] <= 0:
            continue
        sp = run('root.create_entity', f, ifc_class='IfcSpace', name=rm['id'])
        run('attribute.edit_attributes', f, product=sp, attributes={'LongName': rm['name']})
        v, fc = prism_mesh(rm['poly'], rm['z'], rm['z'] + rm['h'])
        rep = run('geometry.add_mesh_representation', f, context=body, vertices=[[list(p) for p in v]], faces=[[list(t) for t in fc]])
        run('geometry.assign_representation', f, product=sp, representation=rep)
        run('geometry.edit_object_placement', f, product=sp, matrix=np.eye(4))
        run('aggregate.assign_object', f, relating_object=storeys[rm['level']], products=[sp])
        q = run('pset.add_qto', f, product=sp, name='Qto_SpaceBaseQuantities')
        a = area(rm['poly'])
        per = sum(math.dist(rm['poly'][i], rm['poly'][(i + 1) % len(rm['poly'])]) for i in range(len(rm['poly'])))
        run('pset.edit_qto', f, qto=q, properties={'GrossFloorArea': round(a, 3), 'GrossPerimeter': round(per, 3), 'Height': rm['h']})
        prov(sp, rm.get('src', 'DRAWING' if rm['level'] == 'GF' else 'BROCHURE'), {'Note': 'Area measured on wall centre lines'})

    # fixtures and furniture from the model's own geometry
    for name, g in OBJ.items():
        if not (name.startswith('FURN_') or name.startswith('FIX_')) or not g['f']:
            continue
        lvl = 'SF' if '_SF_' in name else 'GF'
        cls = 'IfcFurniture' if name.startswith('FURN_') else ('IfcSanitaryTerminal' if any(k in name for k in ('wc', 'lavatory', 'shower')) else 'IfcFurniture')
        label = g['props'].get('label', name)
        e = run('root.create_entity', f, ifc_class=cls, name=label)
        rep = run('geometry.add_mesh_representation', f, context=body, vertices=[[list(map(float, v)) for v in g['v']]], faces=[[list(t) for t in g['f']]])
        run('geometry.assign_representation', f, product=e, representation=rep)
        x, y, z = g['loc']
        place(e, lvl, M(x, y, z, g['rot']))
        prov(e, 'ASSUMED', {'Placement': 'Typical placement, not measured'})
    f.write(path)
    return path
