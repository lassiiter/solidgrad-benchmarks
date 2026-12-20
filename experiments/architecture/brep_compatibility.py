"""Report byte digests and topology for the three migration controls."""

import hashlib
import json

from benchmarks.gradients.architecture import CONTROLS, control


def digest(value):
    return hashlib.sha256(value).hexdigest()


def measure(program):
    cap = program.capture(program.initial_theta().tolist())
    record = {
        field: digest(getattr(cap, field)())
        for field in (
            "vertices_f64_bytes",
            "triangles_u32_bytes",
            "corner_normals_f64_bytes",
            "attr_triangles_u32_bytes",
            "triangle_faces_u32_bytes",
            "export_step_bytes",
        )
    }
    record["spec"] = digest(program.spec_json.encode())
    record["signature"] = cap.signature.as_tuple()
    return record


if __name__ == "__main__":
    data = {name: measure(control(name)) for name in CONTROLS}
    print(json.dumps(data, sort_keys=True, indent=2))
