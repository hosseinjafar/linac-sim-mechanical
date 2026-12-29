"""3D plot that keeps the camera when settings change.

st.plotly_chart rebuilds the plot whenever the figure changes, which resets the
view. This component updates the existing plot instead, using Plotly.react.
"""

import streamlit as st
from plotly.offline import get_plotlyjs

_library = st.components.v2.component(
    "plotly_library",
    js=get_plotlyjs() + "\nexport default function () {}",
    isolate_styles=False,
)

_viewer = st.components.v2.component(
    "linac_viewer",
    js="""
export default function ({ data, parentElement }) {
  let plot = parentElement.querySelector(".linac-plot");
  if (!plot) {
    plot = document.createElement("div");
    plot.className = "linac-plot";
    parentElement.appendChild(plot);
  }
  plot.latest = data;
  const draw = () => {
    if (!window.Plotly) return setTimeout(draw, 100);
    const figure = JSON.parse(plot.latest);
    window.Plotly.react(plot, figure.data, figure.layout, { responsive: true });
  };
  draw();
}
""",
    isolate_styles=False,
)


def show(figure, key):
    _library(key=f"{key}_library")
    _viewer(data=figure.to_json(), key=key)
