import pytest

from depthkit.soundspeed import mackenzie, outside_range


def test_check_value():
    # 1550.744 m/s at T = 25 C, S = 35 ppt, D = 1000 m
    assert mackenzie(25.0, 35.0, 1000.0) == pytest.approx(1550.744, abs=5e-4)


def test_surface_fresh_reference():
    # At T = 0, S = 35, D = 0 the equation reduces to the constant term.
    assert mackenzie(0.0, 35.0, 0.0) == pytest.approx(1448.96)


def test_salinity_increases_speed():
    assert mackenzie(10.0, 36.0, 100.0) - mackenzie(10.0, 35.0, 100.0) == pytest.approx(
        1.340 - 1.025e-2 * 10.0
    )


def test_depth_increases_speed_at_fixed_temperature():
    speeds = [mackenzie(4.0, 35.0, d) for d in range(0, 8001, 500)]
    assert all(b > a for a, b in zip(speeds, speeds[1:]))


def test_outside_range():
    assert outside_range(15.0, 35.0, 100.0) == []
    assert outside_range(0.5, 35.0, 100.0) == ["temperature"]
    assert outside_range(15.0, 10.0, 9000.0) == ["salinity", "depth"]
