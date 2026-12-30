"""Imaging panel simulation.

A primary-beam model only: no scatter, penumbra or inverse-square falloff.
The couch does not attenuate.
"""

import numpy as np

from . import geometry

PANEL_PIXELS = 400
# Attenuation per cm, chosen to look like a megavoltage image
PHANTOM_MU = 0.05
BB_MU = 1.5
BB_RADIUS = 0.25
# RGB green and purple. They add up to white, so matching images look grey
OVERLAY_COLORS = ((0.4, 0.85, 0.15), (0.6, 0.15, 0.85))


def pixel_centers(machine, pixels=PANEL_PIXELS):
    """Pixel centre coordinates (cm) along either panel axis."""
    size = machine.panel_size / pixels
    return (np.arange(pixels) + 0.5) * size - machine.panel_size / 2


def _to_gantry(points, actual):
    """Couch coordinates to gantry coordinates."""
    fixed = geometry.couch_to_fixed(
        points,
        actual["couch_x"], actual["couch_y"], actual["couch_z"],
        actual["couch_rotation"], actual["couch_pitch"], actual["couch_roll"],
    )
    return fixed @ geometry.rot_y(actual["gantry"])


def _cross(ax, ay, bx, by):
    return ax * by - ay * bx


def _path_lengths(source, triangles, xs, ys, panel_z):
    """Length of each source-to-pixel ray that lies inside a closed mesh."""
    total = np.zeros((len(ys), len(xs)))
    # Triangles are projected onto the panel, then only the pixels they cover are visited
    below = triangles[(triangles[:, :, 2] < source[2]).all(axis=1)]
    scale = (panel_z - source[2]) / (below[:, :, 2] - source[2])
    shadows = source[:2] + scale[:, :, None] * (below[:, :, :2] - source[:2])
    normals = np.cross(below[:, 1] - below[:, 0], below[:, 2] - below[:, 0])
    heights = np.einsum("ij,ij->i", normals, below[:, 0] - source)

    for shadow, normal, height in zip(shadows, normals, heights):
        a, b, c = shadow
        area = _cross(*(b - a), *(c - a))
        if abs(area) < 1e-9:
            continue  # seen edge-on
        low, high = shadow.min(axis=0), shadow.max(axis=0)
        i0, i1 = np.searchsorted(xs, [low[0], high[0]])
        j0, j1 = np.searchsorted(ys, [low[1], high[1]])
        if i0 == i1 or j0 == j1:
            continue
        x, y = np.meshgrid(xs[i0:i1], ys[j0:j1])
        inside = np.ones(x.shape, dtype=bool)
        for start, end in ((a, b), (b, c), (c, a)):
            edge = end - start
            inside &= _cross(*edge, x - start[0], y - start[1]) * area > 0
        dx, dy, dz = x - source[0], y - source[1], panel_z - source[2]
        facing = normal[0] * dx + normal[1] * dy + normal[2] * dz
        distance = height / facing * np.sqrt(dx**2 + dy**2 + dz**2)
        # Leaving the mesh adds the distance, entering it subtracts
        total[j0:j1, i0:i1] += np.where(inside, np.sign(facing) * distance, 0)
    return np.abs(total)


def _bb_lengths(source, centers, xs, ys, panel_z):
    """Length of each ray that lies inside the ball bearings."""
    x, y = np.meshgrid(xs, ys)
    rays = np.stack([x, y, np.full(x.shape, panel_z)], axis=-1) - source
    rays /= np.linalg.norm(rays, axis=-1, keepdims=True)
    total = np.zeros(x.shape)
    for center in centers:
        offset = center - source
        miss_squared = offset @ offset - (rays @ offset) ** 2
        total += 2 * np.sqrt(np.clip(BB_RADIUS**2 - miss_squared, 0, None))
    return total


def _field_mask(corners, xs, ys):
    x, y = np.meshgrid(xs, ys)
    mask = np.ones(x.shape, dtype=bool)
    for start, end in zip(corners, np.roll(corners, -1, axis=0)):
        mask &= _cross(end[0] - start[0], end[1] - start[1], x - start[0], y - start[1]) >= 0
    return mask


def simulate_panel_image(
    machine, actual, sag_deg, phantom_mesh, bbs=None, pixels=PANEL_PIXELS
):
    """Return a 2D array: the attenuated field as seen by the panel.

    Values run from 0 (no beam) to 1 (open beam). Rows go from T to G and
    columns from A to B, in cm on the panel.
    """
    image = np.zeros((pixels, pixels))
    closed = (
        actual["mlc_a"] + actual["mlc_b"] <= 0 or actual["jaw_g"] + actual["jaw_t"] <= 0
    )
    if closed:
        return image
    panel_z = machine.sad - machine.sdd
    centers = pixel_centers(machine, pixels)
    # A tiny shift stops rays from landing exactly on shared triangle edges
    xs, ys = centers + 1.3e-7, centers + 3.1e-7
    source = geometry.source_position(machine, sag_deg, actual["gantry"])
    corners = geometry.field_on_plane(machine, actual, sag_deg, z=panel_z)

    triangles = _to_gantry(phantom_mesh.vertices, actual)[phantom_mesh.faces]
    attenuation = PHANTOM_MU * _path_lengths(source, triangles, xs, ys, panel_z)
    if bbs is not None:
        attenuation += BB_MU * _bb_lengths(source, _to_gantry(bbs, actual), xs, ys, panel_z)
    mask = _field_mask(corners[:, :2], xs, ys)
    image[mask] = np.exp(-attenuation[mask])
    return image


def overlay_images(first, second):
    """Return an RGB array comparing two panel images.

    The first image is green and the second purple, so where they agree is grey.
    """
    green, purple = np.array(OVERLAY_COLORS)
    return first[..., None] * green + second[..., None] * purple
