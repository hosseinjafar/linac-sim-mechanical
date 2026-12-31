# Linac mechanical simulator

A simple mechanical linac model for studying how gravity (gantry sag and
collimator errors) changes the radiation field size, position and rotation. For every parameter in the linac simulation, we can set off-set and gain, allowing us to simulate sub-optimalities in the linac components and seeing how field size and images are impacted.

![Linac mechanical simulator](data/image.png)

The current linac parameters:

| Component | Parameters | Notes |
|---|---|---|
| **Gantry** | Angle; sag; angle offset and gain | Sag values at 0°, 90°, 180° and 270°, plus sag offset and gain |
| **Collimator** | Angle; Jaw G; Jaw T; MLC A; MLC B | Each component has offset and gain; jaw and MLC values are positions |
| **Couch** | Rotation about Z; pitch about X; roll about Y; translations X, Y and Z | Rotation, pitch, roll and translations have offset and gain |
| **Imaging panel** | Position; offset and gain; gantry rotation | — |
| **Phantom** | Shape; centre position X, Y and Z; X-, Y- and Z-axis rotations; BB positions | Cube: length, width and height. Cylinder: length and diameter. STL: uploaded shape. Also BB size and attenuation |
| **Field edges** | `jaw_g`; `jaw_t`; `mlc_a`; `mlc_b` | Distance from the central axis: G jaw, T jaw, A MLC and B MLC, respectively |
| **Geometry** | Source-to-axis distance (SAD); source-to-panel distance; sag pivot Y and Z; panel size and resolution | — |

## Install and run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
streamlit run app.py
```

## Layout

| File | Purpose | Status |
|---|---|---|
| `app.py` | Streamlit user interface | 3D view, beam's-eye view, field table |
| `linac_sim/config.py` | Machine dimensions and settings | Done |
| `linac_sim/geometry.py` | All coordinate math | Done |
| `linac_sim/scene.py` | Shapes shown in 3D | Done |
| `linac_sim/views.py` | Plotly figures | Done |
| `linac_sim/viewer.py` | 3D plot that keeps your camera angle | Done |
| `linac_sim/phantom.py` | Cube and cylinder with BBs, STL import | Done |
| `linac_sim/imaging.py` | Panel image and overlay | Done |
| `linac_sim/export.py` | Raw panel image export | Done |
| `linac_sim/io_excel.py` | Excel import and export | To do |
| `tests/` | Hand-calculated checks | Geometry and 3D scene |

## Web demo (GitHub Pages)

The live project can be viewed here:
[https://hosseinjafar.github.io/linac-sim-mechanical/](https://hosseinjafar.github.io/linac-sim-mechanical/)

`python build_demo.py` writes `docs/index.html`, which runs the app in the
browser with [stlite](https://github.com/whitphx/stlite). It needs internet
access to load. Rebuild and commit it after changing the app.

## Image export

The download button gives a zip with three `.npy` files: the current image,
gantry + 180 and collimator + 180. Each is a 400 x 400 float array on the 40 cm
panel, from 0 (no beam) to 1 (open beam). Rows go from T to G and columns from
A to B, as the panel records them.

Files are named `G_{gantry}_C_{collimator}_T_{couch rotation}.npy`, using the
set angles (without gain or offset) written from 0 up to 360.

## Phantom

Choose a cube (length along the couch, width, height) or a cylinder (length,
diameter; lying along the couch, tip toward G). The centre is given as x from
the couch central axis, y from the couch origin and z above the couch surface,
which is 5 cm below the isocentre with the couch at zero. Rotations are about the
phantom centre: couch x, then y, then z. BB positions are measured from the
phantom centre and move and rotate with it.

An uploaded STL file replaces the shape and has no BBs. The same position and
rotation controls apply, using the centre of its bounding box, and it starts
resting on the couch.

## Conventions

**Fixed coordinates** (cm, origin at isocentre), standing at the foot of the
couch facing the gantry:

- +X is to the right (B side); -X is the A side
- +Y is toward the gantry (G); -Y is away from it (T)
- +Z is up

**Angles** (degrees)

- Gantry: 0 is on top, 90 is to the right (clockwise facing the gantry)
- Collimator: positive is counter-clockwise seen from the source (IEC 61217)
- Couch rotation (about Z): positive is counter-clockwise seen from above (IEC 61217)
- Couch pitch (about X): positive raises the G end
- Couch roll (about Y): positive lowers the B side

The three couch rotations are centred on the isocentre and applied after the
couch translations: roll first, then pitch, then rotation.

**Field edges** `jaw_g`, `jaw_t`, `mlc_a`, `mlc_b` are distances from the
central axis at the isocentre plane. Positive means away from the axis.

**Errors:** `actual = nominal * gain + offset`. Angles are first wrapped to
(-180, 180].

**Gantry sag** is how far the head droops toward the floor (a tilt angle),
entered at gantry 0, 90, 180 and 270 and linearly interpolated. Enter positive
values; the direction follows from the gantry angle. The field moves toward G at
gantry 0, toward T at 180, and down in the room at 90 (toward B) and 270
(toward A). In between, the two components scale with cos and sin of the gantry
angle.

## Modelling assumptions to check

- The head tilts about a point set by `sag_pivot_y` and `sag_pivot_z` in
  `config.py`. The default is the source, giving a shift of `SAD * tan(sag)`.
  This choice strongly affects the shift: a pivot level with the isocentre gives
  almost none. Set it to match your machine or your measurements.
- The imaging panel rotates with the gantry but does not sag.
- MLC banks are straight edges, like jaws.
- The panel image is primary beam only: no scatter, penumbra or inverse-square
  falloff, and the couch does not attenuate. Attenuation values and BB size are
  set in `imaging.py`.
