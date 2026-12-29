"""Plotly figures."""

import plotly.graph_objects as go


def beams_eye_view(nominal_corners, actual_corners):
    """Field outlines on the isocentre plane: B to the right, G at the top."""
    figure = go.Figure()
    for name, corners, dash in (
        ("Nominal", nominal_corners, "dash"),
        ("Actual", actual_corners, "solid"),
    ):
        closed = list(corners) + [corners[0]]
        figure.add_trace(go.Scatter(
            x=[c[0] for c in closed],
            y=[c[1] for c in closed],
            mode="lines",
            name=name,
            line={"dash": dash},
        ))
    figure.update_xaxes(title="A  <  X (cm)  >  B")
    figure.update_yaxes(title="T  <  Y (cm)  >  G", scaleanchor="x", scaleratio=1)
    figure.update_layout(height=600, uirevision="bev")
    return figure

# TODO: 3D view of gantry, collimator, couch, phantom, panel and beam
