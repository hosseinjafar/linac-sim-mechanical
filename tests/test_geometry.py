import numpy as np
import pytest

from linac_sim import geometry as g
from linac_sim.config import Machine, Param, Settings

MACHINE = Machine()


def metrics(sag=0.0, **params):
    actual = g.actual_values(Settings(**params))
    return g.field_metrics(g.field_on_plane(MACHINE, actual, sag))


def test_gantry_90_puts_source_on_the_right():
    source = g.gantry_to_fixed(g.source_position(MACHINE, 0.0, 90), 90)
    np.testing.assert_allclose(source, [100, 0, 0], atol=1e-9)


def test_collimator_rotates_field():
    assert metrics(collimator=Param(30))["rotation"] == pytest.approx(30)


def test_offset_and_gain_change_size_and_center():
    result = metrics(mlc_b=Param(5, offset=0.2), jaw_g=Param(5, gain=1.1))
    assert result["width_ab"] == pytest.approx(10.2)
    assert result["length_gt"] == pytest.approx(10.5)
    assert result["center_x"] == pytest.approx(0.1)
    assert result["center_y"] == pytest.approx(0.25)


def test_sag_moves_field_toward_gantry():
    result = metrics(sag=1.0)
    assert result["center_x"] == pytest.approx(0, abs=1e-9)
    assert result["center_y"] == pytest.approx(100 * np.tan(np.radians(1)), abs=0.01)


@pytest.mark.parametrize("gantry", [0, 90, 180, 270])
def test_sag_moves_field_toward_floor(gantry):
    actual = g.actual_values(Settings(gantry=Param(gantry)))
    center = g.field_on_plane(MACHINE, actual, 1.0).mean(axis=0)
    shift = g.gantry_to_fixed(center, actual["gantry"])
    d = 100 * np.tan(np.radians(1))
    expected = {0: [0, d, 0], 90: [0, 0, -d], 180: [0, -d, 0], 270: [0, 0, -d]}
    np.testing.assert_allclose(shift, expected[gantry], atol=0.01)


@pytest.mark.parametrize("gantry, expected", [(0, 1.0), (45, 0.5), (315, 0.5), (-180, -1.0)])
def test_sag_interpolation(gantry, expected):
    assert g.sag_angle(gantry, (1.0, 0.0, -1.0, 0.0)) == pytest.approx(expected)


def test_couch_translates_then_rotates():
    point = g.couch_to_fixed([1, 0, 0], 1, 0, 0, 90)
    np.testing.assert_allclose(point, [0, 2, 0], atol=1e-9)


@pytest.mark.parametrize("point, pitch, roll, expected", [
    ([0, 1, 0], 90, 0, [0, 0, 1]),  # G end goes up
    ([1, 0, 0], 0, 90, [0, 0, -1]),  # B side goes down
    ([1, 0, 0], 90, 90, [0, 1, 0]),  # roll first, then pitch
])
def test_couch_pitch_and_roll_about_isocentre(point, pitch, roll, expected):
    moved = g.couch_to_fixed(point, 0, 0, 0, 0, pitch, roll)
    np.testing.assert_allclose(moved, expected, atol=1e-9)
