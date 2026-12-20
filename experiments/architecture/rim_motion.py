"""Check frozen replay and spin velocities on both sides of a grid point."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import solidgrad as sg
import solidgrad._solidgrad as native


def check(program, radians):
    row = {"radians": radians}
    t = [math.degrees(radians), 2.0]
    try:
        row["stage"] = "capture"
        cap = program.capture(t, circle_segments=24)
        row["vertices"] = cap.num_vertices
        row["triangles"] = cap.num_triangles
        row["mesh_volume"] = cap.volume
        faces = np.frombuffer(cap.triangles_u32_bytes(), dtype=np.uint32).reshape(-1, 3)
        edges = Counter((int(a), int(b)) for f in faces for a, b in zip(f, np.roll(f, -1)))
        row["unpaired_directed_edges"] = sum(
            count for (a, b), count in edges.items()
            if a == b or count != 1 or edges[(b, a)] != 1
        )
        row["stage"] = "moments"
        row["volume_spin"] = cap.plate_moments_jacobian()[0][0]
        row["stage"] = "forward"
        v = np.frombuffer(cap.forward_velocities_bytes(0), dtype=np.float64)
        row["max_speed"] = float(np.max(np.abs(v)))
        row["stage"] = "backward"
        weights = np.cos(0.37 * np.arange(3 * cap.num_vertices))
        adj, _ = cap.backward_bytes(weights.tobytes())
        row["weighted_spin"] = adj[0]
        row["adjoint_error"] = abs(float(adj[0] - weights @ v))
        for h in [1e-7, 1e-6, 1e-5]:
            row["stage"] = "frozen replay"
            result = {"h_degrees": h}
            row.setdefault("replay", []).append(result)
            try:
                plus, minus = (
                    np.frombuffer(cap.evaluate_frozen_f64_bytes([t[0] + s * h, t[1]]),
                                  dtype=np.float64)
                    for s in (1, -1)
                )
                fd = (plus - minus) / (2 * h)
                result["max_error"] = float(np.max(np.abs(fd - v)))
            except Exception as error:
                result["refusal"] = str(error)
        del row["stage"]
    except Exception as error:
        row["refusal"] = str(error)
    return row


def main():
    model = sg.Model()
    spin = model.param("degrees", 0.0)
    radius = model.param("r", 2.0)
    tool = model.cylinder(radius, 8.0).rotate(0.0, 0.0, spin)
    program = model.compile(model.cube(10.0, 10.0, 6.0) - tool.translate(5.0, 5.0, -1.0))
    angles = [-7e-4, -1e-5, -5.5e-7, -1e-7, 0.0, 1e-7, 5.5e-7, 1e-5, 7e-4]
    print(json.dumps({
        "extension_sha256": hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),
        "cases": [check(program, a) for a in angles],
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
