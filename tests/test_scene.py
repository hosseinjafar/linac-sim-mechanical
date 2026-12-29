import io

import numpy as np

from linac_sim import geometry, phantom
from linac_sim.config import Machine, Param, Settings
from linac_sim.scene import build_scene

MACHINE = Machine()


def scene_for(**params):
    actual = geometry.actual_values(Settings(**params))
    return build_scene(
        MACHINE, actual, 0.0, actual["gantry"], phantom.default_box(), phantom.default_bbs()
    )


def part(scene, name):
    return next(p.mesh for p in scene.parts if p.name == name)


def test_phantom_sits_on_couch_and_moves_with_it():
    scene = scene_for(couch_x=Param(3), couch_z=Param(2))
    box, top = part(scene, "Phantom"), part(scene, "Couch top")
    np.testing.assert_allclose(box.bounds.mean(axis=0), [3, 0, 2], atol=1e-9)
    assert box.bounds[0][2] == top.bounds[1][2]
    np.testing.assert_allclose(scene.bbs[0], [3, 0, 2], atol=1e-9)


def test_blade_edge_lines_up_with_field_edge():
    edge_x = part(scene_for(mlc_b=Param(7)), "MLC B").bounds[0][0]
    # Ray from the source through the blade edge, at the isocentre plane
    assert np.isclose(edge_x * MACHINE.sad / MACHINE.mlc_distance, 7)


def test_stl_is_converted_to_cm_and_centred():
    mesh = phantom.default_box(100)
    mesh.apply_translation([50, 0, 0])
    loaded = phantom.load_stl(io.BytesIO(mesh.export(file_type="stl")))
    np.testing.assert_allclose(loaded.bounds, [[-5, -5, -5], [5, 5, 5]], atol=1e-6)
