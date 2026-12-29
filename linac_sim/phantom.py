"""Phantom meshes and BBs.

Couch coordinates (cm): x lateral, y along the couch (+ toward G), z up.
Shapes are built centred on the origin and then positioned with `place`.
"""

from itertools import product

import numpy as np
import trimesh

from . import geometry

# Couch top, relative to the isocentre with the couch at zero
COUCH_SURFACE_Z = -5.0


def box(width, length, height):
    return trimesh.creation.box(extents=(width, length, height))


def box_bbs(width, length, height):
    """Ball bearings of a box: centre, 8 corners and 4 lateral face centres."""
    x, y, z = width / 2, length / 2, height / 2
    corners = list(product((-x, x), (-y, y), (-z, z)))
    faces = [(-x, 0, 0), (x, 0, 0), (0, -y, 0), (0, y, 0)]
    return np.array([(0, 0, 0), *corners, *faces], dtype=float)


def cylinder(length, diameter):
    """Cylinder lying along the couch."""
    mesh = trimesh.creation.cylinder(radius=diameter / 2, height=length, sections=64)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    return mesh


def cylinder_bbs(length):
    """Ball bearings at the tip (toward G), centre and tail."""
    return np.array([(0, length / 2, 0), (0, 0, 0), (0, -length / 2, 0)], dtype=float)


def place(points, center, rotation=(0, 0, 0)):
    """Rotate about the phantom centre, then move it to its place on the couch.

    center is (x, y, height above the couch surface). rotation is in degrees
    about the couch x, y and z axes, applied in that order.
    """
    rx, ry, rz = rotation
    matrix = geometry.rot_z(rz) @ geometry.rot_y(ry) @ geometry.rot_x(rx)
    x, y, height = center
    return np.asarray(points) @ matrix.T + [x, y, COUCH_SURFACE_Z + height]


def default_box(size=10.0):
    return box(size, size, size)


def default_bbs(size=10.0):
    return box_bbs(size, size, size)


def load_stl(file, mm_to_cm=True):
    """Load a path or binary file object. STL files carry no units; mm is usual.

    The mesh is centred on the couch origin.
    """
    mesh = trimesh.load(file, file_type="stl", force="mesh")
    if len(mesh.faces) == 0:
        raise ValueError("No triangles found in the STL file")
    if mm_to_cm:
        mesh.apply_scale(0.1)
    mesh.apply_translation(-mesh.bounds.mean(axis=0))
    return mesh
