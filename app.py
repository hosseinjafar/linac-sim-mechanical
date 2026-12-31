"""Run with: streamlit run app.py"""

import io
from dataclasses import replace

import pandas as pd
import streamlit as st

from linac_sim import export, geometry, imaging, phantom, viewer, views
from linac_sim.config import SAG_TABLE_ANGLES, Machine, Param, Settings
from linac_sim.scene import build_scene

st.set_page_config(page_title="Linac mechanical simulator", layout="wide")
st.title("Linac mechanical simulator")

machine = Machine()
defaults = Settings()

def param_inputs(name, label):
    with st.expander(label):
        return Param(
            st.number_input(
                "Nominal",
                value=float(getattr(defaults, name).nominal),
                key=f"{name}_nominal",
            ),
            st.number_input(
                "Offset", value=0.0, step=0.1, format="%.3f", key=f"{name}_offset"
            ),
            st.number_input(
                "Gain", value=1.0, step=0.001, format="%.3f", key=f"{name}_gain"
            ),
        )


def number_row(prefix, labels, defaults, **options):
    return tuple(
        st.number_input(label, value=float(value), key=f"{prefix}_{label}", **options)
        for label, value in zip(labels, defaults)
    )


def shape_inputs():
    """Return the mesh and BBs of the chosen shape, centred on the origin."""
    with st.expander("Shape"):
        shape = st.radio("Shape", ("Cube", "Cylinder"), horizontal=True)
        size_options = {"min_value": 0.1, "step": 0.5}
        if shape == "Cube":
            length, width, height = number_row(
                shape, ("Length (cm)", "Width (cm)", "Height (cm)"), (10, 10, 10),
                **size_options,
            )
            mesh = phantom.box(width, length, height)
            auto_bbs = phantom.box_bbs(width, length, height)
        else:
            length, width = number_row(
                shape, ("Length (cm)", "Width (cm)"), (10, 10), **size_options
            )
            mesh = phantom.cylinder(length, width)
            auto_bbs = phantom.cylinder_bbs(length)
        with st.expander("BB positions (cm)"):
            st.caption(
                "From the phantom centre, before rotation. Add or delete rows as "
                "needed. Changing the shape or size resets the table."
            )
            table = st.data_editor(
                pd.DataFrame(auto_bbs, columns=["x", "y", "z"]),
                num_rows="dynamic",
                hide_index=True,
                key=f"bbs_{shape}_{auto_bbs.tolist()}",
            )
    return mesh, table.dropna().to_numpy(float)


def placement_inputs(prefix, rest_height, default_z):
    with st.expander("Center position (cm)"):
        st.caption(
            "x from the couch central axis (+ to B), y from the couch origin "
            f"(+ to G), z above the couch surface ({rest_height:g} rests on it "
            "when not rotated)."
        )
        center = number_row(
            f"{prefix}center", ("x", "y", "z"), (0, 0, default_z), step=0.5
        )
    with st.expander("Rotation (deg)"):
        st.caption("About the phantom centre: x first, then y, then z.")
        rotation = number_row(
            f"{prefix}rot", ("Rot x", "Rot y", "Rot z"), (0, 0, 0), step=1.0
        )
    return center, rotation


inputs = {}
with st.sidebar:
    st.header("Settings")
    with st.expander("Gantry"):
        inputs["gantry"] = param_inputs("gantry", "Angle (deg)")
        with st.expander("Sag (deg)"):
            st.caption("Droop toward the floor. Enter positive values.")
            sag_table = tuple(
                st.number_input(
                    f"At gantry {angle}", value=0.0, step=0.1, format="%.3f"
                )
                for angle in SAG_TABLE_ANGLES
            )
    with st.expander("Collimators"):
        for name, label in (
            ("jaw_g", "Jaw G (cm)"),
            ("jaw_t", "Jaw T (cm)"),
            ("mlc_a", "MLC A (cm)"),
            ("mlc_b", "MLC B (cm)"),
            ("collimator", "Collimator rotation (deg)"),
        ):
            inputs[name] = param_inputs(name, label)
    with st.expander("Couch"):
        for name, label in (
            ("couch_x", "Couch X, lateral, + to B (cm)"),
            ("couch_y", "Couch Y, long, + to G (cm)"),
            ("couch_z", "Couch Z, + up (cm)"),
            ("couch_rotation", "Couch rotation, about Z (deg)"),
            ("couch_pitch", "Couch pitch, about X, + G end up (deg)"),
            ("couch_roll", "Couch roll, about Y, + B side down (deg)"),
        ):
            inputs[name] = param_inputs(name, label)
    st.header("Phantom")
    phantom_mesh, bbs = shape_inputs()
    # Filled after the upload, but shown above it
    placement = st.container()
    stl_file = st.file_uploader("STL file (replaces the shape above)", type="stl")
    stl_in_mm = st.checkbox("STL units are mm", value=True)

    prefix, rest_height, default_z = "", phantom_mesh.extents[2] / 2, 5
    if stl_file is not None:
        try:
            phantom_mesh = phantom.load_stl(io.BytesIO(stl_file.getvalue()), stl_in_mm)
            bbs = None
            # Separate keys, so each file starts resting on the couch
            prefix = f"stl_{stl_file.file_id}_{stl_in_mm}_"
            rest_height = default_z = phantom_mesh.extents[2] / 2
        except Exception as error:  # a bad file can fail in many ways
            st.error(f"Could not read the STL file, showing the chosen shape. {error}")
    with placement:
        center, rotation = placement_inputs(prefix, rest_height, default_z)

phantom_mesh.vertices = phantom.place(phantom_mesh.vertices, center, rotation)
if bbs is not None:
    bbs = phantom.place(bbs, center, rotation)

settings = Settings(sag_table=sag_table, **inputs)
actual = geometry.actual_values(settings)
nominal = geometry.actual_values(
    Settings(**{name: Param(p.nominal) for name, p in inputs.items()})
)
sag = geometry.sag_angle(actual["gantry"], settings.sag_table)

nominal_corners = geometry.field_on_plane(machine, nominal)
actual_corners = geometry.field_on_plane(machine, actual, sag)

plot_column, table_column = st.columns([2, 1])
with plot_column:
    st.subheader("3D view")
    scene = build_scene(
        machine, actual, sag, nominal["gantry"], phantom_mesh, bbs,
        phantom.COUCH_SURFACE_Z,
    )
    view = st.radio("View", list(views.CAMERAS), horizontal=True)
    viewer.show(views.linac_3d(scene, view), key="view3d")
    st.caption("Drag to rotate, scroll to zoom. Click a legend entry to hide a part.")
with table_column:
    st.subheader("Field")
    table = pd.DataFrame({
        "Nominal": geometry.field_metrics(nominal_corners),
        "Actual": geometry.field_metrics(actual_corners),
    })
    table["Difference"] = table["Actual"] - table["Nominal"]
    st.dataframe(table.style.format("{:.3f}"))
    st.metric("Sag at this gantry angle (deg)", f"{sag:.3f}")

iso_column, panel_column = st.columns(2)
with iso_column:
    st.subheader("Beam's-eye view at the isocentre plane")
    st.plotly_chart(views.beams_eye_view(nominal_corners, actual_corners))
with panel_column:
    st.subheader("Beam's-eye view on the imaging panel")
    if not phantom_mesh.is_watertight:
        st.warning("The STL surface has holes, so the panel image may be wrong.")
    image = imaging.simulate_panel_image(machine, actual, sag, phantom_mesh, bbs)
    panel_z = machine.sad - machine.sdd
    st.plotly_chart(views.panel_view(
        image,
        imaging.pixel_centers(machine),
        geometry.field_on_plane(machine, nominal, z=panel_z),
    ))


def opposed_image(name):
    """Panel image and field corners with one set angle turned by 180 degrees."""
    param = getattr(settings, name)
    turned = replace(settings, **{name: replace(param, nominal=param.nominal + 180)})
    values = geometry.actual_values(turned)
    turned_sag = geometry.sag_angle(values["gantry"], settings.sag_table)
    return (
        imaging.simulate_panel_image(machine, values, turned_sag, phantom_mesh, bbs),
        geometry.field_on_plane(machine, values, turned_sag, z=panel_z),
    )


outline = geometry.field_on_plane(machine, nominal, z=panel_z)
current_corners = geometry.field_on_plane(machine, actual, sag, z=panel_z)
gantry_image, gantry_corners = opposed_image("gantry")
collimator_image, collimator_corners = opposed_image("collimator")

gantry_column, collimator_column = st.columns(2)
for column, label, symbol, second, second_corners in (
    (gantry_column, "Gantry", "θ", gantry_image, gantry_corners),
    (collimator_column, "Collimator", "θ", collimator_image, collimator_corners),
):
    with column:
        st.subheader(f"{label} {symbol} and {symbol} + 180°")
        st.plotly_chart(
            views.overlay_view(
                imaging.overlay_images(image, second),
                imaging.pixel_centers(machine),
                outline,
                (
                    (f"Green: {label.lower()} {symbol}", current_corners),
                    (f"Purple: {label.lower()} {symbol} + 180°", second_corners),
                ),
            ),
            key=f"overlay_{label}",
        )

st.subheader("Export raw panel images")
g, c, t = (nominal[name] for name in ("gantry", "collimator", "couch_rotation"))
raw_images = {
    export.image_name(g, c, t): image,
    export.image_name(g + 180, c, t): gantry_image,
    export.image_name(g, c + 180, t): collimator_image,
}
st.download_button(
    "Download images (.zip)",
    export.zip_npy(raw_images),
    file_name=f"{export.image_name(g, c, t)}.zip",
    mime="application/zip",
)
st.caption(
    ", ".join(f"{name}.npy" for name in raw_images)
    + ". T is the couch rotation. Rows go from T to G, columns from A to B."
)
