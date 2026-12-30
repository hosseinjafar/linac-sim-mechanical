"""Everything shown in 3D, in fixed (room) coordinates.

Part shapes and sizes are only for display. Edit them here.
"""

from dataclasses import dataclass, field

import numpy as np
import trimesh

from . import geometry
from .config import Machine

FLOOR_Z = -130.0


@dataclass
class Part:
    name: str
    mesh: trimesh.Trimesh
    color: str
    opacity: float = 1.0


@dataclass
class Line:
    name: str
    points: np.ndarray
    color: str
    dash: str = "solid"


@dataclass
class Scene:
    parts: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    source: np.ndarray = None
    bbs: np.ndarray = None


def _box(x, y, z):
    """Box from (min, max) ranges."""
    ranges = np.array([x, y, z], dtype=float)
    mesh = trimesh.creation.box(extents=ranges[:, 1] - ranges[:, 0])
    mesh.apply_translation(ranges.mean(axis=1))
    return mesh


def _moved(mesh, transform):
    """Copy of a mesh with a function applied to its vertices."""
    return trimesh.Trimesh(transform(mesh.vertices), mesh.faces, process=False)


def _blades(machine, actual):
    """MLC banks and jaws in head coordinates, as (name, mesh, color)."""
    z_mlc = machine.sad - machine.mlc_distance
    z_jaw = machine.sad - machine.jaw_distance
    # Edge positions shrink towards the source
    k_mlc = machine.mlc_distance / machine.sad
    k_jaw = machine.jaw_distance / machine.sad
    a, b = actual["mlc_a"] * k_mlc, actual["mlc_b"] * k_mlc
    g, t = actual["jaw_g"] * k_jaw, actual["jaw_t"] * k_jaw
    across, depth = (-9, 9), 8
    mlc_z, jaw_z = (z_mlc - 1.5, z_mlc + 1.5), (z_jaw - 1.5, z_jaw + 1.5)
    return [
        ("MLC A", _box((-a - depth, -a), across, mlc_z), "#1f77b4"),
        ("MLC B", _box((b, b + depth), across, mlc_z), "#17becf"),
        ("Jaw G", _box(across, (g, g + depth), jaw_z), "#d62728"),
        ("Jaw T", _box(across, (-t - depth, -t), jaw_z), "#ff7f0e"),
    ]


def build_scene(
    machine: Machine, actual, sag_deg, nominal_gantry, phantom, bbs=None, couch_surface=None
):
    """phantom is a trimesh mesh in couch coordinates; bbs are points in the same.

    The couch top is at couch_surface, or under the phantom if that is not given.
    """
    scene = Scene()
    gantry = actual["gantry"]
    panel_z = machine.sad - machine.sdd

    def add(name, mesh, color, opacity=1.0):
        scene.parts.append(Part(name, mesh, color, opacity))

    def rigid(points):
        return geometry.gantry_to_fixed(points, gantry)

    def sagging(points):
        return rigid(geometry.apply_sag(points, sag_deg, gantry, machine))

    def rotated_head(points):
        return sagging(points @ geometry.rot_z(actual["collimator"]).T)

    def on_couch(points):
        return geometry.couch_to_fixed(
            points,
            actual["couch_x"], actual["couch_y"], actual["couch_z"],
            actual["couch_rotation"], actual["couch_pitch"], actual["couch_roll"],
        )

    def pedestal(points):
        """The foot stays flat on the floor; the top follows the tilted couch."""
        upright = geometry.couch_to_fixed(
            points,
            actual["couch_x"], actual["couch_y"], actual["couch_z"],
            actual["couch_rotation"],
        )
        is_top = points[:, 2:] > points[:, 2].mean()
        return np.where(is_top, on_couch(points), upright)

    # Gantry: drum and panel do not sag
    drum = trimesh.creation.cylinder(radius=55, height=40, sections=48)
    drum.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    drum.apply_translation([0, 140, 0])
    add("Gantry drum", _moved(drum, rigid), "#9aa5b1")
    half = machine.panel_size / 2
    panel_arm = trimesh.util.concatenate([
        _box((-5, 5), (half, 122), (panel_z - 6, panel_z - 2)),
        _box((-5, 5), (112, 122), (panel_z - 6, -40)),  # joins the drum
    ])
    add("Panel arm", _moved(panel_arm, rigid), "#7b8794")
    add("Imaging panel", _moved(_box((-half, half), (-half, half), (panel_z - 2, panel_z)), rigid),
        "#2f9e44", 0.8)

    # Linac arm and head
    top = machine.sad
    arm = trimesh.util.concatenate([
        _box((-15, 15), (20, 122), (top + 5, top + 30)),
        _box((-15, 15), (102, 122), (40, top + 30)),  # joins the drum
    ])
    add("Linac arm", _moved(arm, sagging), "#bcccdc")
    add("Linac head", _moved(_box((-20, 20), (-20, 20), (top + 1, top + 30)), sagging),
        "#829ab1")
    shell = trimesh.creation.cylinder(radius=22, height=54, sections=48)
    shell.apply_translation([0, 0, top - 28])
    add("Collimator", _moved(shell, sagging), "#829ab1", 0.12)
    for name, mesh, color in _blades(machine, actual):
        add(name, _moved(mesh, rotated_head), color)

    # Couch and phantom
    couch_top = phantom.bounds[0][2] if couch_surface is None else couch_surface
    floor = FLOOR_Z - actual["couch_z"]  # the pedestal stays on the floor
    add("Couch top", _moved(_box((-26, 26), (-150, 30), (couch_top - 4, couch_top)), on_couch),
        "#486581")
    add("Couch base", _moved(_box((-15, 15), (-150, -110), (floor, couch_top - 4)), pedestal),
        "#627d98")
    add("Phantom", _moved(phantom, on_couch), "#e8b4bc", 0.35)
    if bbs is not None:
        scene.bbs = on_couch(bbs)

    # Beam
    source = geometry.source_position(machine, sag_deg, gantry)
    iso_field = geometry.field_on_plane(machine, actual, sag_deg)
    panel_field = geometry.field_on_plane(machine, actual, sag_deg, z=panel_z)
    scene.source = rigid(source)
    pyramid = trimesh.Trimesh(
        rigid(np.vstack([source, panel_field])),
        [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        process=False,
    )
    add("Beam", pyramid, "#f2c200", 0.18)
    for name, corners in (("Field at isocentre", iso_field), ("Field on panel", panel_field)):
        scene.lines.append(Line(name, rigid(np.vstack([corners, corners[:1]])), "#b08900"))

    axis_end = geometry.project_to_plane(
        source, geometry.apply_sag(np.zeros((1, 3)), sag_deg, gantry, machine), panel_z
    )[0]
    scene.lines.append(Line("Beam axis", rigid(np.array([source, axis_end])), "#d64545"))
    nominal_axis = np.array([[0, 0, machine.sad], [0, 0, panel_z]])
    scene.lines.append(Line(
        "Nominal axis", geometry.gantry_to_fixed(nominal_axis, nominal_gantry), "#333333", "dash"
    ))
    return scene
