"""Test signed seam perturbations at ten nonzero grid indices."""

import json
import math

import numpy as np
import solidgrad as sg

from rim_motion import check


def main():
    model = sg.Model()
    spin = model.param("degrees", 0.0)
    radius = model.param("r", 2.0)
    tool = model.cylinder(radius, 8.0).rotate(0.0, 0.0, spin).translate(5.0, 5.0, -1.0)
    program = model.compile(model.cube(10.0, 10.0, 6.0) - tool)
    rng = np.random.default_rng(849021)
    indices = rng.choice(99, size=10, replace=False) + 1
    offsets = rng.uniform(2e-6, 4e-4, size=10)
    cases = []
    for k, offset in zip(indices, offsets):
        for sign in (-1, 1):
            result = check(program, k * math.tau / 100 + sign * offset)
            result.update(grid_index=int(k), offset_rad=sign * offset)
            cases.append(result)
    print(json.dumps({"cases": cases}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
