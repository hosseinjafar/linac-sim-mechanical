"""Run with: streamlit run app.py"""

import io

import pandas as pd
import streamlit as st

from linac_sim import geometry, imaging, phantom, viewer, views
from linac_sim.config import SAG_TABLE_ANGLES, Machine, Param, Settings
from linac_sim.scene import build_scene

st.set_page_config(page_title="Linac gravity simulator", layout="wide")
st.title("Linac gravity simulator")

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
            ("couch_rotation", "Couch rotation (deg)"),
        ):
            inputs[name] = param_inputs(name, label)
    st.header("Phantom")
    stl_file = st.file_uploader("STL file (default: 10 cm box with BBs)", type="stl")
    stl_in_mm = st.checkbox("STL units are mm", value=True)

phantom_mesh, bbs = phantom.default_box(), phantom.default_bbs()
if stl_file is not None:
    try:
        phantom_mesh = phantom.load_stl(io.BytesIO(stl_file.getvalue()), stl_in_mm)
        bbs = None
    except Exception as error:  # a bad file can fail in many ways
        st.error(f"Could not read the STL file, showing the default box. {error}")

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
        machine, actual, sag, nominal["gantry"], phantom_mesh, bbs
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
