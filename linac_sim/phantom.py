"""Phantom meshes, in couch coordinates (cm)."""

import trimesh


def default_box(size=10.0):
    return trimesh.creation.box(extents=(size, size, size))


def load_stl(file, mm_to_cm=True):
    """Load a path or binary file object. STL files carry no units; mm is usual.

    The mesh is centred on the couch origin.
    """
    mesh = trimesh.load(file, file_type="stl", force="mesh")
    if mm_to_cm:
        mesh.apply_scale(0.1)
    mesh.apply_translation(-mesh.bounds.mean(axis=0))
    return mesh
