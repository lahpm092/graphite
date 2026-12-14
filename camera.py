from ink import *
import skin

sx = np.r_[rotation[0], 0]
sy = np.r_[-rotation[1], 0]
up = np.array([0.0, 0, 1])


def basis(tilt, spin):
    a = spin * pi / 180
    b = tilt * pi / 180
    right = sx * cos(a) + sy * sin(a)
    y = sy * cos(a) - sx * sin(a)
    return right, y * cos(b) + up * sin(b)


class Stage:
    def __init__(self, ppm=11):
        self.pages = np.load("runs/pages.npz")
        self.ppm = ppm
        self.name = None
        self.v, self.f = skin.prepare()

    def load(self, name):
        if name != self.name:
            self.frames = self.pages[name]
            self.paper = Paper(self.frames, self.ppm)
            self.name = name
        return len(self.frames)

    def render(
        self, k, size=(1280, 720), span=261, center=None, tilt=20, spin=0, mode=0, heat=0, blank=False
    ):
        j = int(np.clip(k, 0, len(self.frames) - 1))
        f = self.frames[j]
        w, h = size
        out = np.empty((h, w, 3), "uint8")
        right, y = basis(tilt, spin)
        if center is None:
            center = sx * 39 + sy * (-18) + up * 23
        cam = np.array([*center, *right, *y, w / span, heat, *sx, *sy], "f")
        ink = None if blank else addr(self.paper.until(j + 1))
        lib.draw_frame(addr(f), ct.c_void_p(out.ctypes.data), w, h, addr(cam), ink, self.ppm, mode)
        return Image.fromarray(out)


if __name__ == "__main__":
    s = Stage()
    n = s.load("nova")
    k = np.flatnonzero(s.frames[:, 35] > 0.42)[-1050]
    t = s.frames[k, 29:32]
    print(k, t)
    for i, kw in enumerate(
        [
            dict(span=320, center=sx * 60),
            dict(span=206, center=t + sx * 42 + up * 23, tilt=38),
            dict(span=172, center=t + sx * 30 + up * 25, tilt=53, spin=-45),
            dict(mode=2, span=310, center=t + sx * 88 - sy * 42, tilt=16),
            dict(span=118, center=t + sx * 14 + up * 22, tilt=53, spin=-15, heat=1),
        ]
    ):
        st = time.perf_counter()
        im = s.render(k, **kw)
        print(i, time.perf_counter() - st)
        im.save("build/test%d.jpg" % i, quality=95)
