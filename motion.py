"""Parametric strokes -> desired motor tasks, sampled at 240 Hz. No graphics calls."""

import numpy as np
from math import sin, cos, pi
from scipy.interpolate import CubicSpline

RATE = 240
a = pi * 0.244
# map sheet x-right, y-down to pronated hand frame
rotation = np.array([[cos(a), -sin(a)], [-sin(a), -cos(a)]])


class Page:
    def __init__(self, seed=11):
        self.paths = []
        self.r = np.random.default_rng(seed)
        self.tag = "drills"

    def add(self, pts, f=0.46, tempo=1, curve=True, taper=0.68):
        p = np.asarray(pts, float).reshape(-1, 2)
        p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 0.001]]
        if len(p) < 2:
            return
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        line = np.linspace(0, t[-1], max(len(p) * 6, int(t[-1] * 3), 10))
        if curve and len(p) > 2:
            p = CubicSpline(t, p, bc_type="natural")(line)
        else:
            p = np.stack([np.interp(line, t, z) for z in p.T], 1)
        self.paths.append((self.tag, p, f, tempo, taper))

    def ellipse(self, x, y, w, h, f=0.42, start=0, end=360, tilt=0, **kw):
        t = np.linspace(start * pi / 180, end * pi / 180, max(8, int(abs(end - start) / 13)))
        c, s = cos(tilt * pi / 180), sin(tilt * pi / 180)
        self.add(
            np.array(
                [x + c * w * np.cos(t) - s * h * np.sin(t), y + s * w * np.cos(t) + c * h * np.sin(t)]
            ).T,
            f,
            **kw,
        )

    def plan(self):
        keys = []
        index = []
        prev = None
        total = 0
        for j, (tag, p, weight, tempo, taper) in enumerate(self.paths):
            if prev is None:
                prev = p[0]
            ds = np.linalg.norm(p[0] - prev)
            n = round(RATE * (0.119 + ds / 218 + 0.011 * np.sqrt(ds)))
            t = np.linspace(0, 1, n)[:, None]
            z = t * t * t * (10 + t * (-15 + 6 * t))
            route = prev + (p[0] - prev) * z
            lift = (1.62 + min(ds * 0.035, 2)) * np.sin(pi * t) ** 1.6
            keys.append(np.c_[route, t * 0, lift])
            total += n
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            L = arc[-1]
            n = max(16, round(RATE * (0.072 + L / (tempo * (78 + min(32, L))))))
            t = np.linspace(0, 1, n)
            distance = L * (t - 0.74 * np.sin(2 * pi * t) / (2 * pi))
            points = np.stack([np.interp(distance, arc, z) for z in p.T], 1)
            pressure = (
                weight
                * (1 - 0.34 * t + 0.17 * np.sin(t * pi + 0.9 * j))
                * (1 - taper * (np.abs(t * 2 - 1) ** 3))
            )
            pressure *= np.minimum(1, np.minimum(t, 1 - t) * n / 5)
            keys.append(np.c_[points, pressure, t * 0])
            index.append((tag, total, total + n, j))
            total += n
            prev = p[-1]
        keys.append(np.c_[np.tile(prev, (45, 1)), np.zeros(45), np.minimum(1, np.arange(45) / 23) ** 2 * 3])
        k = np.concatenate(keys)
        frame = rotation if self.tag != "drills" else np.array([[cos(a), sin(a)], [sin(a), -cos(a)]])
        k[:, :2] = (k[:, :2] - [70, 82]) @ frame
        return k.astype("f"), index


def testset(which=0):
    p = Page()
    if which == 0:
        p.ellipse(59, 65, 15, 13, 0.56, 40, 410)
        p.add([48, 75, 61, 93, 75, 81, 80, 93], 0.52, curve=False)
        p.add([42, 52, 63, 45, 78, 54, 71, 62, 68, 52], 0.32)
        for i in range(5):
            p.add([58 + i * 3, 68, 54 + i * 3, 71], 0.28 + i * 0.09)
    else:
        p.add([31, 60, 54, 48, 71, 82, 96, 92, 102, 88], 0.51)
        for i in range(3):
            p.ellipse(73, 55, 10 - i * 3, 8 - i * 2, 0.32 + i * 0.19, tilt=-26)
        p.add([51, 80, 57, 76, 63, 79, 56, 78, 48, 85], 0.34)
        p.add([98, 111, 79, 131, 74, 126, 50, 114], 0.65)
    return p
