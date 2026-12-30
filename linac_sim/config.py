"""Machine dimensions and user settings. Lengths in cm, angles in degrees."""

from dataclasses import dataclass, field

SAG_TABLE_ANGLES = (0, 90, 180, 270)


@dataclass
class Machine:
    sad: float = 100.0  # source to isocentre
    sdd: float = 160.0  # source to imaging panel
    panel_size: float = 40.0
    # Source to MLC and jaws; only used to draw them in 3D
    mlc_distance: float = 35.0
    jaw_distance: float = 47.0
    # Point the head tilts about, in gantry coordinates
    sag_pivot_y: float = 0.0
    sag_pivot_z: float = 100.0


@dataclass
class Param:
    nominal: float = 0.0
    offset: float = 0.0
    gain: float = 1.0


def _param(nominal=0.0):
    return field(default_factory=lambda: Param(nominal))


@dataclass
class Settings:
    gantry: Param = _param()
    collimator: Param = _param()
    jaw_g: Param = _param(5.0)
    jaw_t: Param = _param(5.0)
    mlc_a: Param = _param(5.0)
    mlc_b: Param = _param(5.0)
    couch_x: Param = _param()
    couch_y: Param = _param()
    couch_z: Param = _param()
    couch_rotation: Param = _param()  # about Z
    couch_pitch: Param = _param()  # about X
    couch_roll: Param = _param()  # about Y
    # Head tilt at each of SAG_TABLE_ANGLES
    sag_table: tuple = (0.0, 0.0, 0.0, 0.0)
