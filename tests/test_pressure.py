import math

import pytest

from depthkit.pressure import (
    DENSITIES,
    DepthError,
    depth_from_pressure,
    gravity,
    pressure_from_depth,
    to_pascals,
    unesco_depth,
)


def test_surface_pressure_is_zero_depth():
    assert depth_from_pressure(101325.0) == 0.0


def test_one_metre_of_seawater():
    # 1025 kg/m^3 * 9.80665 m/s^2 = 10051.81625 Pa per metre
    p = 101325.0 + 1025.0 * 9.80665
    assert depth_from_pressure(p) == pytest.approx(1.0, abs=1e-12)


def test_units_give_same_depth():
    metres = depth_from_pressure(201325.0)
    assert depth_from_pressure(2013.25, surface=1013.25, unit="mbar") == pytest.approx(metres)
    assert depth_from_pressure(20.1325, surface=10.1325, unit="dbar") == pytest.approx(metres)
    assert depth_from_pressure(2.01325, surface=1.01325, unit="bar") == pytest.approx(metres)


def test_fresh_water_is_deeper_for_same_pressure():
    p = 150000.0
    sea = depth_from_pressure(p, density=DENSITIES["seawater"])
    fresh = depth_from_pressure(p, density=DENSITIES["fresh"])
    assert fresh > sea
    assert fresh / sea == pytest.approx(1025.0 / 1000.0)


def test_round_trip():
    for d in (0.0, 0.3, 12.5, 300.0):
        p = pressure_from_depth(d, unit="mbar")
        assert depth_from_pressure(p, surface=1013.25, unit="mbar") == pytest.approx(d, abs=1e-9)


def test_above_surface_is_negative():
    assert depth_from_pressure(100000.0) < 0


def test_bad_inputs():
    with pytest.raises(DepthError):
        to_pascals(1.0, "atm")
    with pytest.raises(DepthError):
        depth_from_pressure(200000.0, density=0)
    with pytest.raises(DepthError):
        gravity(91.0)


def test_gravity_wgs84():
    assert gravity(0) == pytest.approx(9.7803253359)
    assert gravity(90) == pytest.approx(9.8321849379, abs=1e-9)
    assert gravity(-45) == pytest.approx(gravity(45))


def test_unesco_check_value():
    # UNESCO 1983 check value: 9712.653 m at 10000 dbar and 30 degrees
    assert unesco_depth(10000.0, 30.0) == pytest.approx(9712.653, abs=5e-4)


def test_unesco_zero_pressure():
    assert unesco_depth(0.0, 45.0) == 0.0


def test_unesco_close_to_simple_formula_near_surface():
    # At 10 dbar the standard ocean is close to the constant density formula.
    simple = depth_from_pressure(10.0, surface=0.0, unit="dbar")
    assert unesco_depth(10.0, 45.0) == pytest.approx(simple, rel=0.01)
    assert math.isfinite(unesco_depth(6000.0))
