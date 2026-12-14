"""Write a synthetic depth log: descend at 0.2 m/s, hold at 4 m, with sensor noise."""

import random

rng = random.Random(3)
with open("demo_depth.csv", "w") as f:
    f.write("time,depth\n")
    for i in range(300):
        t = i * 0.1
        f.write(f"{t:.1f},{min(t * 0.2, 4.0) + rng.gauss(0, 0.05):.4f}\n")
