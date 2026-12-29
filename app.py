"""Run with: streamlit run app.py"""

import pandas as pd
import streamlit as st

from linac_sim import geometry, views
from linac_sim.config import SAG_TABLE_ANGLES, Machine, Param, Settings

st.set_page_config(page_title="Linac gravity simulator", layout="wide")
st.title("Linac gravity simulator")

machine = Machine()
defaults = Settings()

LABELS = {
    "gantry": "Gantry (deg)",
    "collimator": "Collimator (deg)",
    "jaw_g": "Jaw G (cm)",
    "jaw_t": "Jaw T (cm)",
    "mlc_a": "MLC A (cm)",
    "mlc_b": "MLC B (cm)",
}

inputs = {}
with st.sidebar:
    st.header("Settings")
    for name, label in LABELS.items():
        with st.expander(label, expanded=name in ("gantry", "collimator")):
            inputs[name] = Param(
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
    st.header("Gantry sag (deg)")
    sag_table = tuple(
        st.number_input(f"At gantry {angle}", value=0.0, step=0.1, format="%.3f")
        for angle in SAG_TABLE_ANGLES
    )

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
    st.subheader("Beam's-eye view at the isocentre plane")
    st.plotly_chart(views.beams_eye_view(nominal_corners, actual_corners))
with table_column:
    st.subheader("Field")
    table = pd.DataFrame({
        "Nominal": geometry.field_metrics(nominal_corners),
        "Actual": geometry.field_metrics(actual_corners),
    })
    table["Difference"] = table["Actual"] - table["Nominal"]
    st.dataframe(table.style.format("{:.3f}"))
    st.metric("Sag at this gantry angle (deg)", f"{sag:.3f}")
