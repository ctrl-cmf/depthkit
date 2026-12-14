"""Pressure to depth, sound speed in seawater and a depth filter."""

from .kalman import DepthKalman
from .pressure import depth_from_pressure, gravity, pressure_from_depth
from .soundspeed import mackenzie

__version__ = "0.1.0"

__all__ = [
    "DepthKalman",
    "depth_from_pressure",
    "gravity",
    "mackenzie",
    "pressure_from_depth",
]
