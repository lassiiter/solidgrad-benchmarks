"""Observe independent through-hole motion using the public capture API."""
import csv
import sys
import torch
import solidgrad as sg


def plate(angle):
    m = sg.Model()
    radius = m.param("radius", 1.5)
    spin = m.param("spin", angle)
    tool = m.cylinder(radius, 8.).rotate(0., 0., spin).translate(4., 5., -1.)
    return m.compile(m.cube(20., 10., 6.) - tool)


def run(angle, keep):
    p = plate(angle)
    h = p.capture([1.5, angle], retain_for_grad=keep)
    zero = bytes(24 * h.num_vertices)

    def check(f):
        try:
            return f()
        except sg.DiffError:
            return "refused"
        except sg.SolidGradError as e:
            if "retain_for_grad=false" not in str(e):
                raise
            return "unretained"

    def velocity(i):
        raw = h.forward_velocities_bytes(i)
        v = torch.frombuffer(bytearray(raw), dtype=torch.float64).view(-1, 3)
        return float(v.norm(dim=1).max())

    def load(count):
        return torch.arange(count*3, dtype=torch.float64).cos().numpy().tobytes()

    return [angle, int(keep), h.num_vertices, h.num_triangles,
            check(lambda: h.plate_moments_jacobian()[1][0]),
            check(lambda: velocity(0)), check(lambda: velocity(1)),
            check(lambda: h.backward_bytes(load(h.num_vertices))[0][1]),
            check(lambda: h.backward_with_normals_bytes(zero, load(h.num_corners))[0][1]),
            check(lambda: h.backward_bytes(zero)[0][1])]


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["spin_deg", "retain", "vertices", "triangles", "volume_rate",
                  "max_radius_speed", "max_spin_speed", "position_spin",
                  "normal_spin", "zero_spin"])
    for keep in [True, False]:
        for angle in [0., 360., -360., 1e-6, -1e-6, 0.02, -0.02, 5., 90.]:
            out.writerow(run(angle, keep))
