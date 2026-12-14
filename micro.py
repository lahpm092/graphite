"""Program regression on a second task with the wrist AND whole forearm locked.
Only 3 finger synergies can move. The solver sees no tip target, height or pressure.
"""

from model import *
from scipy.ndimage import gaussian_filter1d
from scipy.signal import lfilter
import json


def digits(u):
    u = np.ascontiguousarray(u, dtype="f")
    x = np.empty((len(u), 56), "f")
    lib.isolated(addr(u), addr(x), len(x))
    assert np.max(np.ptp(x[:, [0, 1, 2, 26, 27, 28]], axis=0)) == 0
    return x


def inputs(x):
    return np.c_[x[:, 29:32], x[:, 35]]


def calibration(seed, n):
    rng = np.random.default_rng(seed)
    u = gaussian_filter1d(rng.normal(size=(n, 3)), 6, axis=0)
    a, b, c = u.T
    u = u / u.std(0) * [0.52, 0.94, 0.31] + [0, 0, -0.155]
    u = u.clip([-0.94, -1.89, -0.6], [1, 1.96, 0.54])
    u[0] = 0
    return u


def features(y):
    out = {}

    def prev(x):
        return np.r_[x[0], x[:-1]]

    def diff(x):
        return x - prev(x)

    def low(x, t):
        a = 1 - np.exp(-1 / t)
        return lfilter([a], [1, a - 1], x)

    x, y, z, p = np.array(y.T, float)
    out["constant"] = np.ones(len(x))
    for key, v in zip(("x", "y", "z", "p"), (x, y, z, p)):
        out[key] = v
        out["D" + key] = diff(v)
        out["DD" + key] = diff(diff(v))
        for t in (3, 9, 24):
            out["avg" + str(t) + key] = low(v, t)
        for key2, w in zip(("x", "y", "z", "p"), (x, y, z, p)):
            if key <= key2:
                out[key + "*" + key2] = v * w
    a = low(diff(x), 1.1)
    b = low(diff(y), 1.1)
    speed = np.sqrt(a * a + b * b + 0.04**2)
    for name, v in [("x", a / speed), ("y", b / speed)]:
        out["friction" + name] = v * p
        out["Dfriction" + name] = diff(v * p)
    return list(out), np.stack(list(out.values()), 1)


def fit():
    u = calibration(244, 8800)
    v = calibration(490, 1800)
    names, A = features(inputs(digits(u)))
    vtarget = inputs(digits(v))
    _, B = features(vtarget)
    train = A[30:]
    truth = u[30:]
    terms = []
    log = []
    best = 1e6
    tested = 0
    # At each depth fit coefficients on the training drives, select by forward
    # rollout on a different calibration sequence, stop when gains are small.
    for step in range(18):
        choices = []
        for i in range(len(names)):
            if i in terms:
                continue
            S = terms + [i]
            weights = np.linalg.lstsq(train[:, S], truth, rcond=1.0e-6)[0]
            trial = digits(B[:, S] @ weights)
            tested += 1
            err = inputs(trial)[30:] - vtarget[30:]
            rms = np.sqrt((err**2).sum(1).mean())
            value = rms + 0.25 * max(0, trial[30:, 54].max() - 0.8)
            choices.append((float(value), i, weights))
        value, i, W = min(choices, key=lambda a: a[0])
        if value > best * 0.997:
            break
        terms.append(i)
        best = value
        weights = W
        log.append([names[i], value])
    print(log)
    return dict(symbols=[names[i] for i in terms], weights=weights.tolist(), trace=log, candidates=tested)


def predict(t, prog):
    names, A = features(t)
    return A[:, [names.index(s) for s in prog["symbols"]]] @ prog["weights"]


def exercise():
    # Held apart from both calibration signals, a miniature eye in a 3.6 mm box.
    from scipy.interpolate import CubicSpline

    keys = []
    last = np.array([0.0, 0.0])

    def push(points, P):
        nonlocal last
        pts = np.array(points).reshape(-1, 2)
        for t in np.linspace(0, 1, 45):
            a = last + (pts[0] - last) * (t * t * (3 - 2 * t))
            keys.append([a[1], a[0], 0.37 * np.sin(t * np.pi) ** 2, 0])
        n = round(24 + np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() * 24)
        for t, a in zip(
            np.linspace(0, 1, n),
            CubicSpline(np.arange(len(pts)), pts, bc_type="natural")(np.linspace(0, len(pts) - 1, n)),
        ):
            keys.append([a[1], a[0], 0, P * min(t * 9, (1 - t) * 9, 1) * (0.87 + 0.13 * np.sin(np.pi * t))])
        last = pts[-1]

    push([-1.6, -0.04, -0.92, -0.49, -0.14, -0.74, 0.67, -0.63, 1.29, -0.26, 1.66, -0.51], 0.26)
    push([-0.52, -0.57, -0.61, -0.13, -0.49, 0.33, -0.12, 0.54, 0.3, 0.35, 0.44, -0.01, 0.38, -0.64], 0.17)
    push([-0.26, -0.23, -0.25, 0.04, -0.07, 0.20, 0.1, -0.03, 0.02, -0.41], 0.21)
    push([-0.88, 0.46, -0.38, 0.67, 0.25, 0.7, 1.08, 0.37], 0.15)
    push([1.14, -0.37, 1.57, -0.75], 0.16)
    keys.extend([[last[1], last[0], 0.25 * t, 0] for t in np.linspace(0, 1, 15)])
    return np.array(keys)


def report():
    prog = fit()
    t = exercise()
    u = predict(t, prog)
    x = digits(u)

    def results(a):
        down = t[:, 3] > 0.035
        err = inputs(a) - t
        return dict(
            tip_mm=float(np.mean(np.sum(err[down, :2] ** 2, axis=1)) ** 0.5),
            load_N=float(np.mean(err[down, 3] ** 2) ** 0.5),
            max_mu=float(a[:, 54].max()),
            missed=int(np.sum(a[down, 35] < 0.02)),
            air_marks=int(np.sum(a[t[:, 2] > 0.04, 35] > 0.02)),
        )

    prog["eye"] = results(x)
    prog["naive"] = results(digits(t[:, :3] - t[:, 3:] * [0, 0, 0.85]))
    print(prog["eye"], prog["naive"])
    np.savez_compressed("runs/micro.npz", frames=x, keys=t, commands=u)
    json.dump(prog, open("runs/micro.json", "w"), indent=1)


if __name__ == "__main__":
    report()


def photo(x, n=None):
    from PIL import Image

    ppm = 250
    h, w = 610, 1040
    m = np.ascontiguousarray(x[:, [30, 29, 31, 35]])
    m[:, :2] += [w / (2 * ppm), h / (2 * ppm)]
    surface = np.zeros((h, w), "f")
    lib.write_marks(addr(surface), w, h, ct.c_float(ppm), addr(m), 0, len(m) if n == None else n)
    pix = np.stack([a + (b - a) * np.exp(-surface * 1.48) for a, b in [(31, 247), (32, 244), (37, 235)]], -1)
    return Image.fromarray(pix.astype("uint8"))


if __name__ == "__main__":
    photo(np.load("runs/micro.npz")["frames"]).save("output/micro.png")
