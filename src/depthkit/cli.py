"""Command line interface."""

import argparse
import csv
import sys

from . import __version__
from .kalman import DepthKalman
from .pressure import (
    DENSITIES,
    PRESSURE_UNITS,
    STANDARD_ATMOSPHERE_PA,
    DepthError,
    depth_from_pressure,
    gravity,
    pressure_from_depth,
    to_pascals,
    unesco_depth,
)
from .soundspeed import mackenzie, outside_range


def _density(args):
    if args.density is not None:
        return args.density
    return DENSITIES[args.water]


def _cmd_depth(args):
    density = _density(args)
    g = gravity(args.lat) if args.lat is not None else None
    kw = {} if g is None else {"g": g}
    surface = args.surface
    if surface is None:
        surface = STANDARD_ATMOSPHERE_PA / to_pascals(1.0, args.unit) if not args.gauge else 0.0
    depth = depth_from_pressure(args.pressure, surface=surface, density=density, unit=args.unit, **kw)
    print(f"{depth:.3f} m")
    if args.unesco:
        sea = (to_pascals(args.pressure, args.unit) - to_pascals(surface, args.unit)) / 10000.0
        lat = args.lat if args.lat is not None else 0.0
        print(f"{unesco_depth(sea, lat):.3f} m  (UNESCO 1983, latitude {lat:g})")
    return 0


def _cmd_pressure(args):
    density = _density(args)
    g = gravity(args.lat) if args.lat is not None else None
    kw = {} if g is None else {"g": g}
    surface = args.surface
    if surface is None:
        surface = 0.0 if args.gauge else STANDARD_ATMOSPHERE_PA / to_pascals(1.0, args.unit)
    p = pressure_from_depth(args.depth, surface=surface, density=density,
                            unit=args.unit, **kw)
    print(f"{p:.3f} {args.unit}")
    return 0


def _cmd_speed(args):
    c = mackenzie(args.temperature, args.salinity, args.depth)
    print(f"{c:.3f} m/s")
    out = outside_range(args.temperature, args.salinity, args.depth)
    if out:
        print("warning: outside the stated range of the Mackenzie equation: " + ", ".join(out),
              file=sys.stderr)
    return 0


def _read_series(path, depth_col, time_col):
    times, depths = [], []
    if path == "-":
        text = sys.stdin.read()
    else:
        with open(path) as f:
            text = f.read()
    delimiter = "," if "," in text else None
    rows = [r for r in csv.reader(text.splitlines(), delimiter=delimiter or " ")]
    rows = [[c for c in r if c.strip()] for r in rows]
    rows = [r for r in rows if r and not r[0].lstrip().startswith("#")]
    if not rows:
        raise DepthError(f"{path} has no readings")
    try:
        [float(x) for x in rows[0]]
    except ValueError:
        header = [h.strip().lower() for h in rows.pop(0)]
        if depth_col is None and "depth" in header:
            depth_col = header.index("depth")
        if time_col is None and "time" in header:
            time_col = header.index("time")
        if not rows:
            raise DepthError(f"{path} has no readings")
    if depth_col is None:
        depth_col = 1 if len(rows[0]) > 1 else 0
    if time_col is None and len(rows[0]) > 1 and depth_col != 0:
        time_col = 0
    for n, row in enumerate(rows, start=1):
        try:
            depths.append(float(row[depth_col]))
            if time_col is not None:
                times.append(float(row[time_col]))
        except (ValueError, IndexError):
            raise DepthError(f"{path}: can't read row {n}: {' '.join(row)}")
    return times, depths


def _cmd_filter(args):
    times, depths = _read_series(args.file, args.depth_col, args.time_col)
    if times:
        steps = [0.0] + [b - a for a, b in zip(times, times[1:])]
        if any(s < 0 for s in steps):
            raise DepthError("time column must not go backwards")
    else:
        if args.dt is None:
            raise DepthError("no time column found, give the sample interval with --dt")
        steps = args.dt
    kf = DepthKalman(args.sensor_std, args.accel_std, initial_depth=depths[0])
    out = kf.filter(depths, steps)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow((["time"] if times else []) + ["depth", "filtered", "speed"])
    for i, (z, (d, v)) in enumerate(zip(depths, out)):
        row = [f"{times[i]:g}"] if times else []
        w.writerow(row + [f"{z:.4f}", f"{d:.4f}", f"{v:.4f}"])
    return 0


def _add_water(p):
    p.add_argument("--water", choices=sorted(DENSITIES), default="seawater",
                   help="water type for the default density (default seawater, 1025 kg/m^3)")
    p.add_argument("--density", type=float, metavar="KG_M3", help="water density, overrides --water")
    p.add_argument("--lat", type=float, metavar="DEG",
                   help="latitude, to use local gravity instead of 9.80665 m/s^2")
    p.add_argument("--surface", type=float, metavar="P",
                   help="pressure at the surface, in the same unit (default: 1 atm)")
    p.add_argument("--gauge", action="store_true",
                   help="the pressure is already gauge pressure (surface is 0)")
    p.add_argument("-u", "--unit", choices=list(PRESSURE_UNITS), default="pa")


def build_parser():
    p = argparse.ArgumentParser(
        prog="depthkit",
        description="Pressure to depth, sound speed in seawater and a depth filter.",
    )
    p.add_argument("--version", action="version", version=f"depthkit {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("depth", help="depth from a pressure reading")
    s.add_argument("pressure", type=float)
    _add_water(s)
    s.add_argument("--unesco", action="store_true",
                   help="also print the UNESCO 1983 depth for a standard ocean")
    s.set_defaults(func=_cmd_depth)

    s = sub.add_parser("pressure", help="pressure at a depth in metres")
    s.add_argument("depth", type=float)
    _add_water(s)
    s.set_defaults(func=_cmd_pressure)

    s = sub.add_parser("speed", help="sound speed in seawater (Mackenzie 1981)")
    s.add_argument("-t", "--temperature", type=float, required=True, metavar="C")
    s.add_argument("-s", "--salinity", type=float, default=35.0, metavar="PPT")
    s.add_argument("-d", "--depth", type=float, default=0.0, metavar="M")
    s.set_defaults(func=_cmd_speed)

    s = sub.add_parser("filter", help="smooth depth readings with a Kalman filter")
    s.add_argument("file", help="CSV or whitespace file, one reading per row ('-' for stdin)")
    s.add_argument("--dt", type=float, metavar="S", help="seconds between readings, if there is no time column")
    s.add_argument("--sensor-std", type=float, default=0.05, metavar="M",
                   help="standard deviation of the sensor noise in metres (default 0.05)")
    s.add_argument("--accel-std", type=float, default=0.5, metavar="A",
                   help="standard deviation of the unmodelled acceleration in m/s^2 (default 0.5)")
    s.add_argument("--depth-col", type=int, help="column index of depth (from 0)")
    s.add_argument("--time-col", type=int, help="column index of time in seconds (from 0)")
    s.set_defaults(func=_cmd_filter)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (DepthError, ValueError, OSError) as e:
        print(f"depthkit: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
