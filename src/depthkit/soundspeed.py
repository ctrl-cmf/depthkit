"""Speed of sound in seawater.

Mackenzie's nine-term equation:

    c = 1448.96 + 4.591 T - 5.304e-2 T^2 + 2.374e-4 T^3
        + 1.340 (S - 35) + 1.630e-2 D + 1.675e-7 D^2
        - 1.025e-2 T (S - 35) - 7.139e-13 T D^3

T is temperature in degrees Celsius, S salinity in parts per thousand and D
depth in metres. Check value given for the equation: 1550.744 m/s at
T = 25 C, S = 35 ppt, D = 1000 m.

Reference:
    K. V. Mackenzie, "Nine-term equation for sound speed in the oceans",
    Journal of the Acoustical Society of America 70(3), 807-812 (1981).
    doi:10.1121/1.386920
"""

# Stated ranges of the equation. Outside them the result is an extrapolation.
RANGES = {
    "temperature": (2.0, 30.0),
    "salinity": (25.0, 40.0),
    "depth": (0.0, 8000.0),
}


def mackenzie(temperature, salinity=35.0, depth=0.0):
    """Sound speed in m/s from temperature (C), salinity (ppt) and depth (m)."""
    t, s, d = temperature, salinity, depth
    return (
        1448.96
        + 4.591 * t
        - 5.304e-2 * t**2
        + 2.374e-4 * t**3
        + 1.340 * (s - 35.0)
        + 1.630e-2 * d
        + 1.675e-7 * d**2
        - 1.025e-2 * t * (s - 35.0)
        - 7.139e-13 * t * d**3
    )


def outside_range(temperature, salinity=35.0, depth=0.0):
    """Names of the inputs that are outside the stated ranges of the equation."""
    values = {"temperature": temperature, "salinity": salinity, "depth": depth}
    return [name for name, (lo, hi) in RANGES.items() if not lo <= values[name] <= hi]
