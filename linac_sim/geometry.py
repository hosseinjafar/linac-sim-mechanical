"""Coordinate math. See README.md for the conventions.

Points are arrays of shape (N, 3) or (3,).

Frames:
  collimator -> (collimator rotation) -> head -> (sag tilt) -> gantry
  gantry -> (gantry rotation) -> fixed
"""

from dataclasses import fields

import numpy as np

from .config import SAG_TABLE_ANGLES, Machine, Param, Settings

ANGLE_NAMES = ("gantry", "collimator", "couch_rotation", "couch_pitch", "couch_roll")


def rot_x(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def wrap180(deg):
    """Wrap an angle to (-180, 180]."""
    return 180.0 - (180.0 - deg) % 360.0


def actual_values(settings: Settings) -> dict:
    """Apply gain and offset to every setting."""
    values = {}
    for f in fields(settings):
        p = getattr(settings, f.name)
        if isinstance(p, Param):
            nominal = wrap180(p.nominal) if f.name in ANGLE_NAMES else p.nominal
            values[f.name] = nominal * p.gain + p.offset
    return values


def sag_angle(gantry_deg, sag_table):
    return float(np.interp(gantry_deg, SAG_TABLE_ANGLES, sag_table, period=360))


def apply_sag(points, sag_deg, gantry_deg, machine: Machine):
    """Droop head points toward the floor about the pivot, giving gantry coordinates.

    The floor direction depends on the gantry angle: a positive sag tilts the
    beam toward G at gantry 0, toward T at 180, and sideways (down in the room)
    at 90 and 270.
    """
    pivot = np.array([0.0, machine.sag_pivot_y, machine.sag_pivot_z])
    gantry = np.radians(gantry_deg)
    rotation = rot_y(-sag_deg * np.sin(gantry)) @ rot_x(sag_deg * np.cos(gantry))
    return (np.asarray(points) - pivot) @ rotation.T + pivot


def gantry_to_fixed(points, gantry_deg):
    return np.asarray(points) @ rot_y(gantry_deg).T


def couch_to_fixed(points, x, y, z, rotation_deg, pitch_deg=0.0, roll_deg=0.0):
    """Translate along the couch axes, then rotate about the isocentre.

    Roll (about Y) is applied first, then pitch (about X), then rotation (about Z).
    """
    matrix = rot_z(rotation_deg) @ rot_x(pitch_deg) @ rot_y(roll_deg)
    return (np.asarray(points) + [x, y, z]) @ matrix.T


def source_position(machine: Machine, sag_deg, gantry_deg):
    """Source position in gantry coordinates."""
    return apply_sag([0.0, 0.0, machine.sad], sag_deg, gantry_deg, machine)


def field_corners(jaw_g, jaw_t, mlc_a, mlc_b):
    """Corners at the isocentre plane, collimator coordinates.

    Order: A-T, B-T, B-G, A-G.
    """
    return np.array([
        [-mlc_a, -jaw_t, 0.0],
        [mlc_b, -jaw_t, 0.0],
        [mlc_b, jaw_g, 0.0],
        [-mlc_a, jaw_g, 0.0],
    ])


def project_to_plane(source, points, z):
    """Follow rays from the source through the points to the plane at height z."""
    t = (z - source[2]) / (points[:, 2] - source[2])
    return source + t[:, None] * (points - source)


def field_on_plane(machine: Machine, actual: dict, sag_deg=0.0, z=0.0):
    """Field corners on a plane perpendicular to the unsagged beam axis.

    z=0 is the isocentre plane; z=machine.sad - machine.sdd is the panel.
    Returns gantry coordinates.
    """
    corners = field_corners(
        actual["jaw_g"], actual["jaw_t"], actual["mlc_a"], actual["mlc_b"]
    )
    head = corners @ rot_z(actual["collimator"]).T
    gantry = actual["gantry"]
    return project_to_plane(
        source_position(machine, sag_deg, gantry),
        apply_sag(head, sag_deg, gantry, machine),
        z,
    )


def field_metrics(corners):
    """Size, centre and rotation of a field given corners from field_on_plane."""
    at, bt, bg, ag = corners[:, :2]
    a_to_b = ((bt - at) + (bg - ag)) / 2
    return {
        "width_ab": (np.linalg.norm(bt - at) + np.linalg.norm(bg - ag)) / 2,
        "length_gt": (np.linalg.norm(ag - at) + np.linalg.norm(bg - bt)) / 2,
        "center_x": corners[:, 0].mean(),
        "center_y": corners[:, 1].mean(),
        "rotation": np.degrees(np.arctan2(a_to_b[1], a_to_b[0])),
    }
