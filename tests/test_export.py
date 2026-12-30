import io
import zipfile

import numpy as np

from linac_sim.export import image_name, zip_npy


def test_image_name_wraps_angles():
    assert image_name(-90, 360, 22.5) == "G_270_C_0_T_22.5"
    assert image_name(-0.00001, 180, 0) == "G_0_C_180_T_0"


def test_zip_npy_keeps_raw_values():
    image = np.array([[0.0, 0.123456789], [1.0, 0.5]])
    with zipfile.ZipFile(io.BytesIO(zip_npy({"a": image}))) as zipped:
        loaded = np.load(io.BytesIO(zipped.read("a.npy")))
    np.testing.assert_array_equal(loaded, image)
