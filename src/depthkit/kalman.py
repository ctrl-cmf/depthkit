"""Kalman filter for noisy depth readings.

The state is depth and vertical speed, so the filter can follow a vehicle that
is moving up or down instead of lagging behind it. Between readings the depth
is assumed to change at the current speed, and the process noise is a random
acceleration of standard deviation accel_std. Only depth is measured.
"""


class DepthKalman:
    """One dimensional Kalman filter with a depth and speed state.

    depth_std is the standard deviation of the depth sensor noise in metres,
    accel_std the standard deviation of the unmodelled acceleration in m/s^2.
    """

    def __init__(self, depth_std, accel_std=0.5, initial_depth=0.0, initial_speed=0.0,
                 initial_depth_std=1.0, initial_speed_std=1.0):
        if depth_std <= 0:
            raise ValueError("depth_std must be positive")
        if accel_std < 0:
            raise ValueError("accel_std must not be negative")
        self.r = depth_std**2
        self.q = accel_std**2
        self.depth = float(initial_depth)
        self.speed = float(initial_speed)
        # Covariance as three values: P = [[p00, p01], [p01, p11]]
        self.p00 = initial_depth_std**2
        self.p01 = 0.0
        self.p11 = initial_speed_std**2

    @property
    def depth_std(self):
        return self.p00**0.5

    def predict(self, dt):
        """Move the state forward by dt seconds."""
        if dt < 0:
            raise ValueError("dt must not be negative")
        self.depth += self.speed * dt
        p00 = self.p00 + 2 * dt * self.p01 + dt * dt * self.p11
        p01 = self.p01 + dt * self.p11
        p11 = self.p11
        # White noise acceleration: integral of the noise over dt.
        q = self.q
        self.p00 = p00 + q * dt**4 / 4
        self.p01 = p01 + q * dt**3 / 2
        self.p11 = p11 + q * dt**2
        return self.depth

    def update(self, measured_depth):
        """Correct the state with a depth reading. Returns the filtered depth."""
        s = self.p00 + self.r
        k0 = self.p00 / s
        k1 = self.p01 / s
        innovation = measured_depth - self.depth
        self.depth += k0 * innovation
        self.speed += k1 * innovation
        p00, p01, p11 = self.p00, self.p01, self.p11
        self.p00 = (1 - k0) * p00
        self.p01 = (1 - k0) * p01
        self.p11 = p11 - k1 * p01
        return self.depth

    def step(self, measured_depth, dt):
        """Predict by dt and then update with the reading."""
        self.predict(dt)
        return self.update(measured_depth)

    def filter(self, depths, dt):
        """Filter a sequence of readings.

        dt is either one time step in seconds or a sequence with the time from
        the previous reading to each reading (the first value is ignored).
        Returns a list of (depth, speed) pairs.
        """
        depths = list(depths)
        if isinstance(dt, (int, float)):
            steps = [float(dt)] * len(depths)
        else:
            steps = [float(x) for x in dt]
            if len(steps) != len(depths):
                raise ValueError("dt sequence must have one value per reading")
        out = []
        for i, z in enumerate(depths):
            if i > 0:
                self.predict(steps[i])
            out.append((self.update(z), self.speed))
        return out
