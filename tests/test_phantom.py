import numpy as np

from linac_sim import geometry, phantom
from linac_sim.config import Machine, Settings
from linac_sim.scene import build_scene


def test_cylinder_lies_along_couch_with_bbs_on_its_ends():
    mesh = phantom.cylinder(20, 8)
    np.testing.assert_allclose(mesh.extents, [8, 20, 8], atol=1e-6)
    assert mesh.is_watertight
    np.testing.assert_allclose(phantom.cylinder_bbs(20)[0], [0, 10, 0])


def test_place_rotates_about_centre_then_moves():
    tip = phantom.place([[0, 10, 0]], center=(1, 2, 5), rotation=(0, 0, 90))
    np.testing.assert_allclose(tip, [[-9, 2, 0]], atol=1e-9)
    # x rotation is applied before z
    tip = phantom.place([[0, 10, 0]], center=(0, 0, 5), rotation=(90, 0, 90))
    np.testing.assert_allclose(tip, [[0, 0, 10]], atol=1e-9)


def test_couch_top_stays_put_when_phantom_moves():
    mesh = phantom.box(10, 10, 10)
    mesh.vertices = phantom.place(mesh.vertices, center=(0, 0, 12))
    actual = geometry.actual_values(Settings())
    scene = build_scene(
        Machine(), actual, 0.0, 0.0, mesh, couch_surface=phantom.COUCH_SURFACE_Z
    )
    top = next(p.mesh for p in scene.parts if p.name == "Couch top")
    assert top.bounds[1][2] == phantom.COUCH_SURFACE_Z
