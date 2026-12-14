# depthkit

Small tools for depth on underwater robots: convert a pressure reading to
depth, work out the speed of sound in seawater, and smooth noisy depth
readings with a Kalman filter. Pure Python, no dependencies.

I kept rewriting these conversions in different scripts while working on
underwater robots, so I put them in one place with tests.

## Install

```
pip install .
```

Needs Python 3.10+.

## Quick example

```
$ depthkit depth 2000 -u mbar
9.817 m

$ depthkit depth 1000 -u dbar --gauge --unesco --lat 45
994.891 m
989.500 m  (UNESCO 1983, latitude 45)

$ depthkit speed -t 25 -s 35 -d 1000
1550.744 m/s

$ cd examples && python3 make_demo_depth.py && cd ..
$ depthkit filter examples/demo_depth.csv | head -4
time,depth,filtered,speed
0,0.0047,0.0047,0.0000
0.1,0.0825,0.0695,0.5193
0.2,-0.0066,0.0218,-0.0515
```

The filter input is a synthetic log made by `examples/make_demo_depth.py`, not a
real dive.

From Python:

```python
from depthkit import DepthKalman, depth_from_pressure, mackenzie

depth_from_pressure(200000)          # 9.817 m, seawater
mackenzie(25, 35, 1000)              # 1550.744 m/s

kf = DepthKalman(depth_std=0.05)
for t, z in readings:
    kf.step(z, dt=0.1)
    print(kf.depth, kf.speed)
```

## Pressure to depth

`depth` takes an absolute pressure and subtracts the surface pressure (one
standard atmosphere unless you give `--surface`). If your sensor is already
zeroed at the surface, use `--gauge`. Depth is gauge pressure divided by
density times gravity.

- Default density is 1025 kg/m^3 for seawater and 1000 kg/m^3 for
  `--water fresh`. Both are only typical values; `--density` sets your own.
- Gravity is 9.80665 m/s^2, or the WGS 84 value for `--lat`.
- Units: pa, hpa, mbar, kpa, dbar, bar, psi.

`--unesco` also prints the Saunders and Fofonoff formula from UNESCO
Technical Papers in Marine Science No. 44 (1983). It takes sea pressure in
decibars and is fitted to a standard ocean (salinity 35, 0 C), so it handles
the compressibility of seawater at depth, which the constant density formula
does not. `pressure` does the conversion the other way.

## Sound speed

`speed` uses Mackenzie's nine-term equation:

K. V. Mackenzie, "Nine-term equation for sound speed in the oceans",
Journal of the Acoustical Society of America 70(3), 807-812 (1981).
doi:10.1121/1.386920

It prints a warning on stderr if temperature, salinity or depth is outside
the range usually given for it: 2 to 30 C, 25 to 40 ppt, 0 to 8000 m. The
result is still printed.

## Depth filter

The filter keeps depth and vertical speed as its state. `--sensor-std` is the
standard deviation of your sensor noise in metres, and `--accel-std` is how
much vertical acceleration you expect that isn't in the constant speed model.
A larger `--accel-std` follows changes faster and smooths less. The defaults
(0.05 m and 0.5 m/s^2) are starting points, not values measured on a sensor.

The input can be CSV or whitespace separated, with or without a header. With
two columns the first is taken as time in seconds and the second as depth,
unless there is a header with `time` and `depth`. With one column, give
`--dt`.

## Limitations

- The constant density conversion ignores how density changes with
  temperature, salinity and pressure. Near the surface this is small, at
  depth it adds up, which is why the UNESCO option is there.
- The UNESCO formula assumes the standard ocean. Real temperature and
  salinity profiles change the depth a little.
- Mackenzie's equation is an empirical fit and uses depth directly instead of
  pressure and latitude.
- The filter assumes the noise is white and Gaussian. Spikes, dropouts and a
  drifting pressure sensor are not handled.
- Only tested with synthetic data.

## Tests

```
pip install -e ".[test]"
pytest
```

## License

MIT
