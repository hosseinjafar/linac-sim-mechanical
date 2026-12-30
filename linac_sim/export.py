"""Export of raw panel images."""

import io
import zipfile

import numpy as np


def image_name(gantry, collimator, table):
    """File name stem from the angles in degrees, each written in [0, 360)."""
    g, c, t = (f"{round(a % 360, 3) % 360:g}" for a in (gantry, collimator, table))
    return f"G_{g}_C_{c}_T_{t}"


def zip_npy(images):
    """Zip file contents holding one .npy file for each name: array pair."""
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
        for name, image in images.items():
            data = io.BytesIO()
            np.save(data, image)
            zipped.writestr(f"{name}.npy", data.getvalue())
    return archive.getvalue()
