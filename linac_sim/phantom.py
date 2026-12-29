"""Phantom meshes, in couch coordinates (cm)."""

from itertools import product

import numpy as np
import trimesh


def default_box(size=10.0):
    return trimesh.creation.box(extents=(size, size, size))


def default_bbs(size=10.0):
    """Ball bearings of the box: centre, 8 corners and 4 lateral face centres."""
    h = size / 2
    corners = list(product((-h, h), repeat=3))
    faces = [(-h, 0, 0), (h, 0, 0), (0, -h, 0), (0, h, 0)]
    return np.array([(0, 0, 0), *corners, *faces], dtype=float)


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
