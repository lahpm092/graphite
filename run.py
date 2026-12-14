from model import *
from motion import *
import time


# array columns q0..25, origin26..28, tip29..31, shaft32..34, load35,
# indentation36..38, normal39..41, contact displacements42..53, mu54, clearance55
def simulate(keys, rule):
    k = np.pad(keys, ((3, 3), (0, 0)), mode="edge").astype("f")
    rule = np.array(rule, "f")
    assert k.shape[1] == 4 and rule.shape == (15,) and lib.stride() == 56
    out = np.empty((len(keys), 56), "f")
    lib.rollout(addr(k), addr(rule), addr(out), len(out))
    return out


def stats(keys, out):
    err = np.linalg.norm(keys[:, :2] - out[:, 29:31], axis=1)
    down = keys[:, 2] > 0.055
    up = keys[:, 3] > 0.18
    F = out[:, 35]
    return dict(
        frames=len(out),
        xy_rms_mm=float(np.mean(err[down] ** 2) ** 0.5),
        p_rms_N=float(np.mean((F[down] - keys[down, 2]) ** 2) ** 0.5),
        missed=float(np.mean(F[down] < 0.035)),
        dragged=float(np.mean(F[up] > 0.035)),
        peak_N=float(F.max()),
        min_pad_load_N=float(out[:, 39:42].min()),
        max_mu=float(out[:, 54].max()),
        min_clearance_mm=float(out[:, 55].min()),
        min_indent_mm=float(out[:, 36:39].min()),
        max_indent_mm=float(out[:, 36:39].max()),
    )


def report(k, r):
    a = time.perf_counter()
    out = simulate(k, r)
    dt = time.perf_counter() - a
    print("Hz", int(len(k) / dt), stats(k, out))
    print("joint span", np.ptp(out[:, :16], axis=0))
    print("Force ranges", out[:, 35:42].min(0), out[:, 35:42].max(0))


if __name__ == "__main__":
    k, _ = testset().plan()
    report(k, [0.18, 0.4, 0.08, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    report(k, [1, 1, 0, 5.4, 2, 0.7, 0.6, 1, 1, 0.42, 0.4, 0.1, 0, 0, 0.52])
