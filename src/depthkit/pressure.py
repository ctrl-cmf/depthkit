"""Pressure to depth conversion.

Depth follows from the hydrostatic relation: the gauge pressure (measured
pressure minus the pressure at the surface) is rho * g * depth.

The simple version assumes a constant water density. For ocean work there is
also the UNESCO 1983 formula, which turns sea pressure in decibars into depth
for a standard ocean and takes the change of gravity with latitude into account.
"""

import math

STANDARD_GRAVITY = 9.80665  # m/s^2

# Typical densities in kg/m^3, used as defaults only. Real water depends on
# temperature, salinity and pressure, so pass your own value if you know it.
DENSITIES = {
    "seawater": 1025.0,
    "fresh": 1000.0,
}

# Factors to pascals.
PRESSURE_UNITS = {
    "pa": 1.0,
    "hpa": 100.0,
    "mbar": 100.0,
    "kpa": 1000.0,
    "dbar": 10000.0,
    "bar": 100000.0,
    "psi": 6894.757293168,
}

STANDARD_ATMOSPHERE_PA = 101325.0


class DepthError(ValueError):
    pass


def to_pascals(value, unit="pa"):
    try:
        return value * PRESSURE_UNITS[unit]
    except KeyError:
        raise DepthError(f"unknown pressure unit '{unit}' (use {', '.join(PRESSURE_UNITS)})")


def gravity(lat):
    """Gravity at sea level for a latitude in degrees (WGS 84 formula)."""
    if not -90.0 <= lat <= 90.0:
        raise DepthError("latitude must be between -90 and 90 degrees")
    s2 = math.sin(math.radians(lat)) ** 2
    return 9.7803253359 * (1 + 0.001931852652 * s2) / math.sqrt(1 - 0.0066943799901 * s2)


def depth_from_pressure(pressure, surface=STANDARD_ATMOSPHERE_PA, density=DENSITIES["seawater"],
                        g=STANDARD_GRAVITY, unit="pa"):
    """Depth in metres from an absolute pressure reading.

    pressure and surface are in the same unit (pascals by default). A reading
    below the surface pressure gives a negative depth.
    """
    if density <= 0:
        raise DepthError("density must be positive")
    if g <= 0:
        raise DepthError("gravity must be positive")
    gauge = to_pascals(pressure, unit) - to_pascals(surface, unit)
    return gauge / (density * g)


def pressure_from_depth(depth, surface=None, density=DENSITIES["seawater"],
                        g=STANDARD_GRAVITY, unit="pa"):
    """Absolute pressure at a depth, in the requested unit.

    surface is the pressure at the surface, in the same unit.
    """
    if density <= 0:
        raise DepthError("density must be positive")
    if surface is None:
        surface = STANDARD_ATMOSPHERE_PA / to_pascals(1.0, unit)
    gauge = depth * density * g
    return surface + gauge / to_pascals(1.0, unit)


def unesco_depth(sea_pressure_dbar, lat=0.0):
    """Depth in metres from sea pressure in decibars.

    Saunders and Fofonoff's formula as given in UNESCO Technical Papers in
    Marine Science No. 44 (1983). Sea pressure is the absolute pressure minus
    one standard atmosphere (10.1325 dbar). It is fitted to a standard ocean
    of salinity 35 (PSS-78) at 0 C. Published check value: 9712.653 m for
    10000 dbar at 30 degrees latitude.
    """
    if not -90.0 <= lat <= 90.0:
        raise DepthError("latitude must be between -90 and 90 degrees")
    p = sea_pressure_dbar
    x = math.sin(math.radians(lat)) ** 2
    g = 9.780318 * (1.0 + (5.2788e-3 + 2.36e-5 * x) * x) + 1.092e-6 * p
    return ((((-1.82e-15 * p + 2.279e-10) * p - 2.2512e-5) * p + 9.72659) * p) / g
