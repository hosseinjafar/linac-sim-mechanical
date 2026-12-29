import numpy as np
import pytest

from linac_sim import geometry, imaging, phantom
from linac_sim.config import Machine, Param, Settings

MACHINE = Machine()
XY = imaging.pixel_centers(MACHINE)


def panel(bbs=None, **params):
    actual = geometry.actual_values(Settings(**params))
    return imaging.simulate_panel_image(MACHINE, actual, 0.0, phantom.default_box(), bbs)


def value(image, x, y):
    return image[np.abs(XY - y).argmin(), np.abs(XY - x).argmin()]


def test_field_is_magnified_and_attenuated_by_the_phantom():
    image = panel()
    lit = XY[image.any(axis=0)]
    assert (lit.min(), lit.max()) == pytest.approx((-8, 8), abs=0.1)
    through_box = np.exp(-imaging.PHANTOM_MU * 10)
    assert value(image, 0.05, 0.05) == pytest.approx(through_box, rel=1e-3)
    # Beside the phantom, inside a wider field
    wide = panel(mlc_b=Param(10))
    assert value(wide, 12, 0) == 1.0


@pytest.mark.parametrize("gantry, shift, x", [(0, {"couch_x": Param(2)}, 3.2),
                                              (90, {"couch_z": Param(2)}, -3.2)])
def test_bb_shadow_follows_couch_and_gantry(gantry, shift, x):
    bb = np.zeros((1, 3))
    params = {"gantry": Param(gantry), **shift}
    difference = panel(**params) - panel(bb, **params)
    rows, columns = np.nonzero(difference > 0.05)
    assert XY[columns].mean() == pytest.approx(x, abs=0.05)
    assert XY[rows].mean() == pytest.approx(0, abs=0.05)
