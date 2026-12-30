"""Plotly figures."""

import plotly.graph_objects as go

from .imaging import OVERLAY_COLORS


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


def panel_view(image, centers, nominal_corners):
    """Panel image with the nominal field outline: B to the right, G at the top."""
    figure = go.Figure(go.Heatmap(
        x=centers, y=centers, z=image.round(3),
        zmin=0, zmax=1, colorscale="gray", showscale=False, name="Panel",
    ))
    return _finish_panel(figure, centers, nominal_corners, "panel")


def overlay_view(rgb, centers, nominal_corners, fields):
    """Two superimposed panel images with their field edges and a legend.

    fields holds (label, corners) for the first and second image.
    """
    step = centers[1] - centers[0]
    figure = go.Figure(go.Image(
        z=(rgb * 255).round().astype("uint8"),
        x0=centers[0], dx=step, y0=centers[0], dy=step,
    ))
    # The second line is narrower and dashed, so both show when they coincide
    for (label, corners), color, line in zip(
        fields, OVERLAY_COLORS, ({"width": 7}, {"width": 4, "dash": "dash"})
    ):
        rgb_color = "rgb({}, {}, {})".format(*(round(255 * c) for c in color))
        _add_outline(figure, corners, label, {"color": rgb_color, **line})
    figure.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers", name="Grey/white: both images agree",
        marker={"color": "#999999", "symbol": "square", "size": 12},
    ))
    figure = _finish_panel(figure, centers, nominal_corners, "overlay", "dot")
    figure.update_layout(legend={"orientation": "h", "y": 1.02, "yanchor": "bottom"})
    return figure


def _add_outline(figure, corners, name, line):
    closed = list(corners) + [corners[0]]
    figure.add_trace(go.Scatter(
        x=[c[0] for c in closed],
        y=[c[1] for c in closed],
        mode="lines",
        name=name,
        line=line,
        showlegend=True,
    ))


def _finish_panel(figure, centers, nominal_corners, revision, dash="dash"):
    _add_outline(
        figure, nominal_corners, "Nominal field", {"dash": dash, "color": "#f2c200"}
    )
    half = centers[-1] + (centers[1] - centers[0]) / 2
    figure.update_xaxes(title="A  <  X on panel (cm)  >  B", range=[-half, half], constrain="domain")
    figure.update_yaxes(
        title="T  <  Y on panel (cm)  >  G",
        range=[-half, half], scaleanchor="x", scaleratio=1, constrain="domain",
    )
    figure.update_layout(height=600, uirevision=revision)
    return figure


# Axis ranges are fixed so the scale does not jump when parts move
RANGES = {"x": (-150, 150), "y": (-170, 170), "z": (-135, 135)}

# name: (camera eye, up direction, projection)
CAMERAS = {
    "3D": ((-1.3, -1.4, 0.7), (0, 0, 1), "perspective"),
    "Front (facing gantry)": ((0, -2, 0), (0, 0, 1), "orthographic"),
    "Side (from B)": ((2, 0, 0), (0, 0, 1), "orthographic"),
    "Top": ((0, 0, 2), (0, 1, 0), "orthographic"),
}


def _camera(name):
    eye, up, projection = CAMERAS[name]
    return {
        "eye": dict(zip("xyz", eye)),
        "up": dict(zip("xyz", up)),
        "center": {"x": 0, "y": 0, "z": 0},
        "projection": {"type": projection},
    }


def _xyz(points):
    return {"x": points[:, 0], "y": points[:, 1], "z": points[:, 2]}


def linac_3d(scene, view="3D"):
    figure = go.Figure()
    for part in scene.parts:
        vertices, faces = part.mesh.vertices, part.mesh.faces
        figure.add_trace(go.Mesh3d(
            **_xyz(vertices),
            i=faces[:, 0], j=faces[:, 1], k=faces[:, 2],
            color=part.color, opacity=part.opacity, flatshading=True,
            name=part.name, hoverinfo="name", showlegend=True,
        ))
    for line in scene.lines:
        figure.add_trace(go.Scatter3d(
            **_xyz(line.points), mode="lines", name=line.name,
            line={"color": line.color, "width": 5, "dash": line.dash},
        ))
    figure.add_trace(go.Scatter3d(
        **_xyz(scene.source[None]), mode="markers", name="Source",
        marker={"color": "#d64545", "size": 5},
    ))
    if scene.bbs is not None:
        figure.add_trace(go.Scatter3d(
            **_xyz(scene.bbs), mode="markers", name="BBs",
            marker={"color": "#111111", "size": 3},
        ))
    # Room directions
    figure.add_trace(go.Scatter3d(
        x=[-70, 70, 0, 0], y=[0, 0, 70, -70], z=[0, 0, 0, 0],
        mode="text", text=["A", "B", "G", "T"], textfont={"size": 18},
        hoverinfo="skip", showlegend=False,
    ))

    span = max(high - low for low, high in RANGES.values())
    axes = {f"{a}axis": {"range": list(r), "title": f"{a.upper()} (cm)"} for a, r in RANGES.items()}
    ratio = {a: (high - low) / span for a, (low, high) in RANGES.items()}
    if CAMERAS[view][2] == "orthographic":
        ratio = {a: 1.4 * r for a, r in ratio.items()}  # flat views look small otherwise
    figure.update_layout(
        height=700,
        margin={"l": 0, "r": 0, "t": 30, "b": 0},
        # Keeps the mouse-adjusted camera until another view is chosen
        uirevision=view,
        scene={**axes, "aspectmode": "manual", "aspectratio": ratio, "camera": _camera(view)},
        legend={"itemsizing": "constant"},
    )
    return figure
