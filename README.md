# bahay-3d

A generator for 3D models of Philippine townhouses and single-attached houses. You describe a
house as plain Python data (walls, openings, slabs, roof, rooms, stairs, furniture) and one build
script turns it into:

- a Blender file, GLB, OBJ and FBX
- an IFC4 file that architects and BIM tools can open, with walls, openings, slabs, stairs and
  room spaces with floor areas
- 2D ground and second floor plans as DXF
- three rendered stills (outside, ground floor, second floor)
- the data for a browser page where you can orbit the house, move furniture, show dimensions
  and drop repair pins on walls and floors, then export the pins as CSV

The repo ships with one made-up house, `src/units/sample_rowhouse.py`, a 5.00 × 7.00 m two-storey
row house, so the pipeline runs end to end.

## Build

Python 3.11 or later. `bpy` is Blender packaged as a Python module, so no Blender install is
needed.

```
pip install -r requirements.txt
cd src
python3 build.py --unit sample_rowhouse              # build, export everything, render 3 stills
python3 build.py --unit sample_rowhouse --no-render  # exports only
SAMPLES=32 SHOTS=1-front python3 build.py --unit sample_rowhouse   # quick preview of one view
```

Output goes to `build/<slug>/` (`export/`, `renders/`, `textures/`), which git ignores.

## View it in the browser

```
python3 tools/publish_web.py sample-rowhouse
cd web && python3 -m http.server 8000
```

Then open http://localhost:8000. `publish_web.py` writes `web/model-<slug>.json` (the GLB as
base64 text, so it loads on static hosts that can't serve binary or LFS files),
`web/plan-<slug>.json`, and adds the house to `web/units.json`, which feeds the house picker.

The page uses three.js from a CDN and has no build step. Furniture moves and repair pins are
kept in the browser's local storage, one list per house.

## Layout

```
src/geom.py              geometry helpers: walls with openings, windows, doors, roof sheets,
                         stair winders, and transform() / drop() / compose() to mirror, shift
                         and combine units
src/furniture.py         movable furniture built from a type and a style (fabric, size, finish)
src/units/<unit>.py      one house as data; unit() returns the keys listed at the top of geom.py
src/build.py             Blender build: textures, materials, geometry, renders and all exports
src/export_ifc.py        IFC4 export
src/export_dxf.py        DXF plan export
tools/publish_web.py     copies a built house into web/
web/                     the 3D page (index.html, app.js, units.json)
```

## Adding a house

Copy `src/units/sample_rowhouse.py`, change the numbers, and give it a new `SLUG`. A variant of
an existing house can start from that house's `unit()` and change it. To get an end unit or a
pair, use `transform(U, mirror=True, dx=...)` and `compose([...])` from `geom.py`; `drop()`
removes walls that two units share.

## Coordinates and units

Metres throughout. x runs across the lot, y toward the rear (0 = front wall centre line) and
z up (0 = ground floor finished floor). The browser page uses three.js axes: (x, z, -y).

## Where each number came from

Every wall, opening, room and dimension carries a source tag, which the IFC export writes as
`Unit_Provenance.Source` and the page colours in its dimension view:

- `DRAWING`: read off a dimensioned plan
- `BROCHURE`: scaled from a sales brochure plan, about ±0.10 m
- `ASSUMED`: a typical value that isn't on any drawing (floor-to-floor height, sills, roof slope)

This keeps it clear which numbers someone should measure on site before relying on them. In the
sample house the tags are only examples, since the whole house is invented.

## Large files

`*.blend`, `*.glb`, `*.fbx` and `*.ifc` are tracked with Git LFS (see `.gitattributes`), so run
`git lfs install` once before committing built models.

## License

MIT
