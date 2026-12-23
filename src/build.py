"""Builds a unit model in Blender (bpy): renders stills and exports .blend, GLB, OBJ, FBX, IFC and DXF.
Run: python3 build.py [--unit sample_rowhouse] [--out DIR] [--no-render]
A unit is described as data by units/<unit>.py (function unit() -> dict, see geom.py); this script only reads it.
"""
import sys, os, math, json, importlib, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from mathutils import Vector
from geom import wall_geometry
import furniture as FURN

def _arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
UNIT = _arg('--unit', 'sample_rowhouse')
U = importlib.import_module('units.' + UNIT).unit()
SLUG = U['SLUG']
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = _arg('--out', os.path.join(ROOT, 'build', SLUG))
TEX = OUT + '/textures'
for d in (TEX, OUT + '/renders', OUT + '/export'):
    os.makedirs(d, exist_ok=True)
RENDER = '--no-render' not in sys.argv

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ------------------------------------------------------------------ textures
rng = np.random.default_rng(7)

def save_tex(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    a = np.ones((h, w, 1)) if alpha is None else alpha[..., None]
    arr = np.concatenate([np.clip(rgb, 0, 1), a], axis=2)
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(arr[::-1].astype(np.float32).ravel())
    p = f'{TEX}/{name}.png'
    img.filepath_raw = p; img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)
    return bpy.data.images.load(p)

def hexrgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

def noise(n, scale, seed):
    r = np.random.default_rng(seed)
    small = r.normal(0, 1, (max(2, n // scale), max(2, n // scale)))
    from numpy import kron
    big = kron(small, np.ones((scale, scale)))[:n, :n]
    return big

def tex_planks(N=640):
    yy, xx = np.mgrid[0:N, 0:N]
    pw = N // 5
    col = xx // pw
    jrow = ((col * 0.37) % 1 * N).astype(int)
    seg = (yy >= jrow).astype(int)
    tints = rng.uniform(0.82, 1.12, 20)
    t = tints[(col * 2 + seg) % 20]
    grain = 0.07 * np.sin(xx * 0.45 + 4 * np.sin(yy * 0.013 + col * 1.7)) + rng.normal(0, 0.03, (N, N))
    c = hexrgb('#a9784c')[None, None, :] * (t * (1 + grain))[..., None]
    groove = ((xx % pw) < 2) | (np.abs(yy - jrow) < 2)
    c[groove] *= 0.5
    return save_tex('planks', c)

def tex_tile(N=512, cells=4, base='#dfe2e3', grout='#a7adb0', name='tile'):
    yy, xx = np.mgrid[0:N, 0:N]
    cs = N // cells
    c = np.ones((N, N, 3)) * hexrgb(base)
    var = rng.uniform(0.95, 1.03, (cells, cells))
    c *= var[(yy // cs), (xx // cs)][..., None]
    g = ((xx % cs) < 3) | ((yy % cs) < 3)
    c[g] = hexrgb(grout)
    return save_tex(name, c)

def tex_paving(N=512):
    yy, xx = np.mgrid[0:N, 0:N]
    cs = N // 4
    u = (xx % cs) / cs; v = (yy % cs) / cs
    c = np.ones((N, N, 3)) * hexrgb('#8d8f8b')
    c *= (1 + rng.normal(0, 0.04, (N, N)))[..., None]
    line = (np.abs(u - v) < 0.035) | (np.abs(u + v - 1) < 0.035) | (u < 0.02) | (v < 0.02)
    c[line] = hexrgb('#e9e8e2')
    return save_tex('paving', c)

def tex_noise(name, base, amp, N=256):
    n = noise(N, 8, 1) * 0.5 + noise(N, 2, 2) * 0.35 + rng.normal(0, 1, (N, N)) * 0.3
    c = hexrgb(base)[None, None, :] * (1 + amp * n)[..., None]
    return save_tex(name, c)

def tex_roof(N=256):
    yy, xx = np.mgrid[0:N, 0:N]
    p = (xx % 64) / 64
    f = np.ones((N, N)); f[p < 0.12] = 1.35; f[(p >= 0.12) & (p < 0.2)] = 0.7
    c = hexrgb('#3c3f42')[None, None, :] * f[..., None]
    return save_tex('roof', c)

def tex_lattice(W=300, H=680):
    a = np.ones((H, W))
    yy, xx = np.mgrid[0:H, 0:W]
    circles = []
    r2 = np.random.default_rng(11)
    for _ in range(4000):
        r = r2.uniform(16, 42); cx = r2.uniform(14 + r, W - 14 - r); cy = r2.uniform(14 + r, H - 14 - r)
        if all((cx - x) ** 2 + (cy - y) ** 2 > (r + q + 9) ** 2 for x, y, q in circles):
            circles.append((cx, cy, r))
    for cx, cy, r in circles:
        sx = r2.uniform(0.75, 1.0)
        a[((xx - cx) / (r * sx)) ** 2 + ((yy - cy) / r) ** 2 < 1] = 0
    c = np.ones((H, W, 3)) * hexrgb('#1c1c1c')
    return save_tex('lattice', c, a)

def tex_rug(W=320, H=400):
    pal = [hexrgb(h) for h in ('#2f7f86', '#4fa3a5', '#8a9a9e', '#d9d6cf', '#1f5e66', '#b7c4c4')]
    c = np.zeros((H, W, 3)); cs = 40
    yy, xx = np.mgrid[0:H, 0:W]
    for j in range(H // cs):
        for i in range(W // cs):
            m1 = rng.integers(len(pal)); m2 = rng.integers(len(pal))
            sl = (slice(j * cs, (j + 1) * cs), slice(i * cs, (i + 1) * cs))
            u = (xx[sl] - i * cs) / cs; v = (yy[sl] - j * cs) / cs
            tri = (u > v) if (i + j) % 2 else (u + v > 1)
            c[sl] = np.where(tri[..., None], pal[m1], pal[m2])
    c[:8] = c[-8:] = c[:, :8] = c[:, -8:] = hexrgb('#e8e4dc')
    return save_tex('rug', c)

def tex_rug2(W=320, H=400):
    pal = [hexrgb(h) for h in ('#8f9396', '#b9bcbd', '#e6e2d8', '#e3b437', '#6d7174')]
    c = np.ones((H, W, 3)) * pal[2]
    r2 = np.random.default_rng(5)
    for _ in range(22):
        x0, y0 = r2.integers(0, W - 60), r2.integers(0, H - 60)
        c[y0:y0 + r2.integers(40, 120), x0:x0 + r2.integers(40, 120)] = pal[r2.integers(len(pal))]
    for k in range(0, W, 64): c[:, k:k + 4] = hexrgb('#222222')
    for k in range(0, H, 80): c[k:k + 4, :] = hexrgb('#222222')
    return save_tex('rug_grey', c)

IMG = dict(planks=tex_planks(), tile=tex_tile(), paving=tex_paving(),
           grass=tex_noise('grass', '#5b8a3c', 0.12), asphalt=tex_noise('asphalt', '#55575a', 0.08),
           roof=tex_roof(), lattice=tex_lattice(), rug=tex_rug(),
           sidewalk=tex_tile(256, 2, '#c4c2bc', '#9d9b95', 'sidewalk'), rug_grey=tex_rug2())

# ------------------------------------------------------------------ materials
def lin(h):
    c = hexrgb(h)
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

MATS = {}
def mk(name, hexcol, rough=0.85, metal=0.0, alpha=1.0, img=None, img_alpha=False):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs['Base Color'].default_value = (*lin(hexcol), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if img is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = IMG[img]
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if img_alpha:
            nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if alpha < 1 or img_alpha:
        for attr, val in (('surface_render_method', 'DITHERED'), ('blend_method', 'HASHED')):
            try: setattr(m, attr, val)
            except Exception: pass
    m.diffuse_color = (*lin(hexcol), alpha)
    MATS[name] = m

for args in [
    ('wall', '#f1efe9'), ('paint_slate', '#5f6e7b'), ('paint_teal', '#3e8a86'), ('paint_grey', '#8e9599'), ('trim', '#f7f7f4'), ('ceil', '#f4f3ef'),
    ('concrete', '#a9a7a1'), ('glass', '#a8cbe0', 0.05, 0.0, 0.28), ('glass_dark', '#26323a', 0.15),
    ('alu', '#3b3e42', 0.4, 0.3), ('door_steel', '#2f7fb8', 0.5, 0.2), ('door_pvc', '#ebe7df', 0.6),
    ('steel', '#1f1f21', 0.4, 0.5), ('stair_conc', '#2b2b2d', 0.7), ('wood', '#a06b3c', 0.6),
    ('fabric_grey', '#bcc6cb', 0.95), ('pillow', '#6fa3b0', 0.9), ('white_furn', '#f3f3f1', 0.5),
    ('wood_light', '#d8c3a0', 0.6), ('stainless', '#b8bbbe', 0.3, 0.6), ('black', '#151515', 0.4),
    ('pink', '#e9b8c0', 0.8), ('teal', '#2f7f86', 0.9), ('porcelain', '#fafafa', 0.2),
    ('counter', '#ececea', 0.3), ('cabinet', '#e2cfae', 0.6), ('mirror', '#ccd3d8', 0.05, 1.0),
    ('bedding', '#fbfbf9', 0.95), ('fabric_dark', '#4a5560', 0.95), ('fabric_olive', '#a6a457', 0.95),
    ('fabric_beige', '#cdbfa8', 0.95), ('orange', '#e07a2a', 0.9), ('wood_dark', '#5a3a28', 0.5),
    ('jute', '#c8b48e', 1.0), ('cabinet_blue', '#4f7fc4', 0.5), ('counter_blue', '#1f3a7a', 0.3),
    ('fridge_red', '#d8331f', 0.35, 0.2), ('mustard', '#d9b44a', 0.9), ('peach', '#efd3c4', 0.85),
]:
    mk(*args)
mk('planks', '#a9784c', 0.55, img='planks'); mk('tile', '#dfe2e3', 0.3, img='tile')
mk('paving', '#8d8f8b', 0.9, img='paving'); mk('grass', '#5b8a3c', 1.0, img='grass')
mk('asphalt', '#55575a', 0.95, img='asphalt'); mk('roof', '#3c3f42', 0.5, 0.4, img='roof')
mk('lattice', '#1c1c1c', 0.6, img='lattice', img_alpha=True); mk('rug', '#2f7f86', 1.0, img='rug')
mk('sidewalk', '#c4c2bc', 0.95, img='sidewalk'); mk('rug_grey', '#b9bcbd', 1.0, img='rug_grey')

# ------------------------------------------------------------------ geometry store
OBJ = {}   # name -> dict(mats, v, f, fm, fuv, loc, rot, props)

def obj(name, loc=(0, 0, 0), rot=0.0, props=None):
    if name not in OBJ:
        OBJ[name] = dict(mats=[], v=[], f=[], fm=[], fuv=[], loc=loc, rot=rot, props=props or {})
    return OBJ[name]

def add(g, it):
    mat, pts, axis, a0, a1, uv = it['mat'], it['pts'], it['axis'], it['a0'], it['a1'], it.get('uv', 'm')
    if mat not in g['mats']: g['mats'].append(mat)
    mi = g['mats'].index(mat)
    sa = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if (sa < 0) != (axis == 'y'):      # wind every prism so its faces point outward (axis y swaps handedness)
        pts = pts[::-1]
    def P(u, v, w):
        if axis == 'z': return (u, v, w)
        if axis == 'y': return (u, w, v)
        return (w, u, v)
    n = len(pts); b = len(g['v'])
    vs = [P(u, v, a0) for u, v in pts] + [P(u, v, a1) for u, v in pts]
    g['v'] += vs
    faces = [list(range(b, b + n))[::-1], list(range(b + n, b + 2 * n))] + [[b + i, b + (i + 1) % n, b + n + (i + 1) % n, b + n + i] for i in range(n)]
    g['f'] += faces; g['fm'] += [mi] * len(faces)
    xs = [p[0] for p in vs]; ys = [p[1] for p in vs]; zs = [p[2] for p in vs]
    g['fuv'] += [(uv, (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))] * len(faces)

items = wall_geometry(U) + U['REC']
# ground, sidewalk and road in front of the lot
lx0, lx1, ly0, ly1 = U['LOT']
GZ = U['GZ']
for o, mat, x0, x1, y0, y1, z0, z1 in [
        ('SITE_grass', 'grass', lx0 - 16, lx1 + 16, ly0 - 0.07, ly1 + 10, -0.45, GZ - 0.06),
        ('SITE_sidewalk', 'sidewalk', lx0 - 16, lx1 + 16, ly0 - 1.57, ly0 - 0.07, -0.40, GZ - 0.04),
        ('SITE_concrete', 'concrete', lx0 - 16, lx1 + 16, ly0 - 1.72, ly0 - 1.57, -0.45, GZ - 0.04),
        ('SITE_asphalt', 'asphalt', lx0 - 16, lx1 + 16, ly0 - 9.7, ly0 - 1.72, -0.55, -0.32)]:
    items.append(dict(obj=o, mat=mat, pts=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)], axis='z', a0=z0, a1=z1, uv='m'))
for it in items:
    g = obj(it['obj'], props={'label': U['FIXTURES'][it['obj']]} if it['obj'] in U['FIXTURES'] else None)
    add(g, it)
for f in U['FURNITURE']:
    r = FURN.build(f['type'], f['style'])
    if f['flip']: FURN.flip_x(r)
    g = obj(f"FURN_{f['level']}_{f['id']}", loc=(f['x'], f['y'], 0.0 if f['level'] == 'GF' else U['SFF']),
            rot=math.radians(f['rot']), props=dict(label=f['label'], level=f['level']))
    for it in r.items: add(g, it)

# ------------------------------------------------------------------ Blender objects
coll = scene.collection
for name, g in OBJ.items():
    if not g['f']: continue
    me = bpy.data.meshes.new(name)
    me.from_pydata(g['v'], [], g['f'])
    for i, p in enumerate(me.polygons): p.material_index = g['fm'][i]
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.new('UVMap')
    for fi, f in enumerate(bm.faces):
        mode, (x0, x1, y0, y1, z0, z1) = g['fuv'][f.index]
        nrm = f.normal; ax = max(range(3), key=lambda i: abs(nrm[i]))
        for l in f.loops:
            c = l.vert.co
            if mode.startswith('fitxz'):
                uv = ((c.x - x0) / max(x1 - x0, 1e-6), (c.z - z0) / max(z1 - z0, 1e-6))
                if mode.endswith('flip'): uv = (1 - uv[0], uv[1])
            elif mode == 'fitxy':
                uv = ((c.x - x0) / max(x1 - x0, 1e-6), (c.y - y0) / max(y1 - y0, 1e-6))
            elif ax == 2: uv = (c.x, c.y)
            elif ax == 0: uv = (c.y, c.z)
            else: uv = (c.x, c.z)
            l[uvl].uv = uv
    bm.to_mesh(me); bm.free()
    for m in g['mats']: me.materials.append(MATS[m])
    ob = bpy.data.objects.new(name, me)
    ob.location = g['loc']; ob.rotation_euler = (0, 0, g['rot'])
    for kk, vv in g['props'].items(): ob[kk] = vv
    coll.objects.link(ob)

# ------------------------------------------------------------------ exports
EX = f'{OUT}/export/{SLUG}'
bpy.ops.export_scene.gltf(filepath=EX + '.glb', export_format='GLB', export_extras=True,
                          export_cameras=False, export_lights=False, export_yup=True)
for fn, label in ((lambda: bpy.ops.wm.obj_export(filepath=EX + '.obj', export_materials=True, path_mode='COPY'), 'OBJ'),
                  (lambda: bpy.ops.export_scene.fbx(filepath=EX + '.fbx', path_mode='COPY', embed_textures=True, apply_unit_scale=True, use_custom_props=True), 'FBX')):
    try: fn()
    except Exception as e: print(label, 'export FAILED', e)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=EX + '.blend')
if os.path.exists(EX + '.blend1'): os.remove(EX + '.blend1')
from export_ifc import export_ifc
from export_dxf import export_dxf
for fn, label in ((lambda: export_ifc(EX + '.ifc', U, OBJ), 'IFC'), (lambda: export_dxf(EX + '-plans.dxf', U, OBJ), 'DXF')):
    try:
        fn(); print(label, 'export ok')
    except Exception as e:
        import traceback; traceback.print_exc(); print(label, 'export FAILED', e)
plan = dict(slug=SLUG, title=U['TITLE'], subtitle=U['SUBTITLE'], lot=U['LOT'],
            rooms=U['ROOMS'],
            furniture=[dict(id=f['id'], label=f['label'], level=f['level'], x=f['x'], y=f['y'], rot=f['rot']) for f in U['FURNITURE']],
            dims=[dict(label=a, p0=b, p1=c, src=d) for (a, b, c, d) in U['DIMS']],
            heights=dict(GZ=U['GZ'], SFF=U['SFF'], CEIL=U['CEIL'], PARA=U['PARA']))
json.dump(plan, open(f'{OUT}/export/plan.json', 'w'), indent=1)
dump = {k: v for k, v in U.items() if k not in ('REC',)}
json.dump(dump, open(EX + '.unit.json', 'w'), indent=1)

if not RENDER:
    sys.exit(0)

# ------------------------------------------------------------------ renders
world = bpy.data.worlds.new('sky'); scene.world = world
try: world.use_nodes = True
except Exception: pass
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (*lin('#8fbbe3'), 1); bg.inputs[1].default_value = 1.0
sun_d = bpy.data.lights.new('sun', 'SUN'); sun_d.energy = 3.6; sun_d.angle = math.radians(3)
sun = bpy.data.objects.new('sun', sun_d); coll.objects.link(sun)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = int(os.environ.get('SAMPLES', 96))
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.render.image_settings.file_format = 'PNG'
try: scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); coll.objects.link(cam); scene.camera = cam
only = os.environ.get('SHOTS')
for c in U['CAMERAS']:
    if only and not any(s in c['name'] for s in only.split(',')): continue
    for ob in scene.objects:
        if ob.type == 'MESH':
            ob.hide_render = any(ob.name.startswith(p) for p in c['hide'])
    cam.location = c['loc']; cam_d.lens = c['lens']
    cam.rotation_euler = (Vector(c['target']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler()
    sun.rotation_euler = tuple(math.radians(a) for a in c['sun'])
    scene.render.filepath = f"{OUT}/renders/{c['name']}.png"
    bpy.ops.render.render(write_still=True)
