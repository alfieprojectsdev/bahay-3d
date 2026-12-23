"""Copy a built house into web/ so the 3D page can show it.

    python3 tools/publish_web.py sample-rowhouse [--label "Sample row house"] [--build build]

Writes web/model-<slug>.json (the GLB as base64 text, so static hosts and pages that cannot
serve binary or Git LFS files still load it), web/plan-<slug>.json, and adds the house to
web/units.json.
"""
import argparse, base64, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('slug')
ap.add_argument('--label')
ap.add_argument('--build', default=os.path.join(ROOT, 'build'))
ap.add_argument('--web', default=os.path.join(ROOT, 'web'))
a = ap.parse_args()

ex = os.path.join(a.build, a.slug, 'export')
with open(os.path.join(ex, a.slug + '.glb'), 'rb') as f:
    glb = base64.b64encode(f.read()).decode()
with open(os.path.join(a.web, f'model-{a.slug}.json'), 'w') as f:
    json.dump({'format': 'glb-base64', 'data': glb}, f)
with open(os.path.join(ex, 'plan.json')) as f:
    plan = json.load(f)
with open(os.path.join(a.web, f'plan-{a.slug}.json'), 'w') as f:
    json.dump(plan, f, indent=1)

path = os.path.join(a.web, 'units.json')
units = json.load(open(path)) if os.path.exists(path) else []
label = a.label or plan.get('title', a.slug).split(',')[0]
units = [u for u in units if u['slug'] != a.slug] + [{'slug': a.slug, 'label': label}]
with open(path, 'w') as f:
    json.dump(units, f, indent=1)
print('published', a.slug, 'to', a.web)
