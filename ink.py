from run import *
from PIL import Image
import json


def sheet_marks(out):
    m = out[:, [29, 30, 31, 35]].copy()
    m[:, :2] = m[:, :2] @ rotation + [70, 82]
    return m


class Paper:
    def __init__(self, out, ppm=12):
        self.ppm = ppm
        self.m = sheet_marks(out)
        self.i = 0
        self.deposits = np.zeros((164 * ppm, 140 * ppm), "f")

    def until(self, j=None):
        if j == None:
            j = len(self.m)
        if j < self.i:
            self.deposits.fill(0)
            self.i = 0
        assert j <= len(self.m)
        lib.write_marks(
            addr(self.deposits),
            self.deposits.shape[1],
            len(self.deposits),
            ct.c_float(self.ppm),
            addr(self.m),
            self.i,
            j,
        )
        self.i = j
        return self.deposits

    def image(self, j=None):
        a = self.until(j)
        h, w = a.shape
        r = np.random.default_rng(432)
        noise = r.standard_normal((h, w), dtype="f") * 2.2
        noise += r.standard_normal((h, 1), dtype="f") * 0.72
        y, x = np.ogrid[-1 : 1 : h * 1j, -1 : 1 : w * 1j]
        base = 1.0 - 0.013 * (x**2 + y**2) + 0.009 * x - 0.019 * y
        t = np.exp(-a * 1.48)
        out = np.empty((h, w, 3), "uint8")
        for c, (low, high) in enumerate([(31, 247), (32, 244), (37, 235)]):
            out[:, :, c] = np.clip((low + (high - low) * t) * base + noise, 0, 255)
        return Image.fromarray(out)


def draw(page, name, controller="inverse", ppm=10, save=False):
    k, idx = page.plan()
    rule = json.load(open("runs/search.json"))["steps"][controller]
    out = simulate(k, rule)
    if save:
        np.savez_compressed("runs/" + name + ".npz", keys=k, frames=out)
    print(
        name,
        len(idx),
        "paths",
        round(len(out) / 240, 1),
        "seconds",
        {
            k: round(v, 4)
            for k, v in stats(k, out).items()
            if k in ["xy_rms_mm", "missed", "dragged", "max_mu", "min_clearance_mm"]
        },
    )
    Paper(out, ppm).image().save("build/" + name + ".png")
    return out
