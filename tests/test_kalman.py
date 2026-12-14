import math
import random

import pytest

from depthkit.kalman import DepthKalman


def rms(errors):
    return math.sqrt(sum(e * e for e in errors) / len(errors))


def test_first_reading_pulls_estimate():
    kf = DepthKalman(depth_std=0.1, initial_depth=0.0, initial_depth_std=10.0)
    kf.update(5.0)
    # Gain is 100 / (100 + 0.01), so the estimate lands very close to the reading.
    assert kf.depth == pytest.approx(5.0, abs=1e-3)


def test_constant_depth_noise_is_reduced():
    rng = random.Random(1)
    truth = 7.0
    sigma = 0.1
    readings = [truth + rng.gauss(0, sigma) for _ in range(2000)]
    kf = DepthKalman(depth_std=sigma, accel_std=0.01, initial_depth=readings[0])
    filtered = [d for d, _ in kf.filter(readings, 0.1)]
    raw_err = rms([z - truth for z in readings[200:]])
    filt_err = rms([d - truth for d in filtered[200:]])
    assert filt_err < raw_err / 2


def test_follows_constant_speed_descent():
    rng = random.Random(2)
    dt, speed = 0.1, 0.3
    readings = [speed * dt * i + rng.gauss(0, 0.05) for i in range(1500)]
    kf = DepthKalman(depth_std=0.05, accel_std=0.1, initial_depth=readings[0])
    out = kf.filter(readings, dt)
    # The speed estimate keeps moving with the noise, so check its average.
    speeds = [v for _, v in out[300:]]
    assert sum(speeds) / len(speeds) == pytest.approx(speed, abs=0.01)
    truth = [speed * dt * i for i in range(1500)]
    assert rms([d - t for (d, _), t in zip(out[300:], truth[300:])]) < 0.05


def test_variance_drops_after_update_and_stays_positive():
    kf = DepthKalman(depth_std=0.2)
    for i in range(50):
        kf.predict(0.2)
        before = kf.p00
        kf.update(3.0)
        assert 0 < kf.p00 < before
        assert kf.p00 * kf.p11 - kf.p01**2 > 0


def test_variable_time_steps():
    kf = DepthKalman(depth_std=0.1, initial_depth=0.0)
    out = kf.filter([0.0, 1.0, 2.0], [0.0, 1.0, 1.0])
    assert len(out) == 3
    with pytest.raises(ValueError):
        kf.filter([1.0, 2.0], [1.0])


def test_bad_parameters():
    with pytest.raises(ValueError):
        DepthKalman(depth_std=0)
    with pytest.raises(ValueError):
        DepthKalman(depth_std=0.1).predict(-1)
