"""An original head-construction grammar in millimetres.
All paths become motor goals before the rig runs. Nothing here paints pixels.
"""

from motion import *


class Sketch(Page):
    def __init__(self, seed, tilt, turn, level):
        super().__init__(seed)
        a = tilt * pi / 180
        self.A = np.array([[cos(a), sin(a)], [-sin(a), cos(a)]])
        self.turn = turn
        self.level = level

    def line(self, p, f=0.5, *, corner=False, tempo=1, taper=0.76, rough=1, body=False):
        arr = np.array(p, float).reshape(-1, 2)
        if not body:
            arr = (arr - [70, 78]) @ self.A + [70, 78]
        self.add(arr, f * self.r.uniform(0.94, 1.06), tempo, not corner, taper)
        tag, a, strength, rate, tp = self.paths[-1]
        # Motor planning variability, correlated over a short distance.
        L = np.linalg.norm(np.diff(a, axis=0), axis=1).sum()
        m = max(2, int(L / 4) + 1)
        j = CubicSpline(np.linspace(0, 1, m), self.r.normal(size=(m, 2)), bc_type="natural")(
            np.linspace(0, 1, len(a))
        )
        a += rough * (self.r.normal(0, 0.092, (1, 2)) + 0.108 * j * np.clip(L / 10, 0.32, 1))
        if self.level >= 2 and L > 19 and self.r.random() < 0.35 and f > 0.29:
            off = self.r.normal(0.02, 0.46, (1, 2))
            sl = (
                slice(0, int(len(a) * self.r.uniform(0.45, 1)))
                if self.r.random() < 0.46
                else slice(len(a) // 3, None)
            )
            self.paths.append((tag, a[sl] + off, 0.18 * strength, 1.25, 0.9))

    def arc(self, x, y, w, h, f=0.37, start=0, end=360, ang=0, **kw):
        a = np.linspace(start, end, max(6, int(abs(end - start) / 20))) * pi / 180
        c, s = cos(ang * pi / 180), sin(ang * pi / 180)
        self.line(
            np.c_[x + c * w * np.cos(a) - s * h * np.sin(a), y + s * w * np.cos(a) + c * h * np.sin(a)],
            f,
            **kw,
        )

    def hatch(self, a, b, d, n, f=0.24, **kw):
        for i, t in enumerate(np.linspace(0, 1, n)):
            q = np.array(a) * (1 - t) + np.array(b) * t
            v = np.array(d[:2]) * (1 - t) + np.array(d[-2:]) * t
            self.line(
                [q + self.r.normal(0, 0.16, 2), q + v * self.r.uniform(0.88, 1.09)],
                f * self.r.uniform(0.84, 1.14),
                tempo=1.25,
                **kw,
            )

    def star(self, x, y, w, ang=0, f=0.5, points=4, **kw):
        t = np.arange(2 * points + 1) * pi / points + ang * pi / 180
        r = np.where(np.arange(len(t)) % 2 == 0, w, 0.36 * w)
        self.line(np.c_[x + r * np.sin(t), y - r * np.cos(t)], f, corner=True, **kw)

    def avoid(self, tags, zones):
        """Clip planned strokes at the silhouettes of foreground accessories, before motion generation."""
        revised = []
        for tag, a, f, s, taper in self.paths:
            if tag not in tags:
                revised.append((tag, a, f, s, taper))
                continue
            points = (a - [70, 78]) @ self.A.T + [70, 78]
            keep = np.ones(len(a), bool)
            for x, y, w, h in zones:
                keep &= np.sum(((points - [x, y]) / [w, h]) ** 2, axis=1) > 1
            for start, end in np.flatnonzero(np.diff(np.r_[False, keep, False])).reshape(-1, 2):
                seg = a[start:end]
                if len(seg) > 1 and np.linalg.norm(np.diff(seg, axis=0), axis=1).sum() > 0.87:
                    revised.append((tag, seg, f, s, taper))
        self.paths = revised

    def guides(self):
        self.tag = "layout"
        self.arc(70, 63, 36, 39, 0.068, 240, 566)
        self.arc(70, 64, 36.7, 38.8, 0.051, 148, 276)
        self.line([27, 71, 65, 73, 112, 70], 0.079)
        self.line([71, 22, 68 + self.turn, 54, 69 + self.turn * 1.3, 86, 69 + self.turn, 114], 0.067)

    def eye(self, x, y, w, h, s, mood="open", gaze=-0.14):
        # u points outwards. Normalize once for foreshortening.
        self.tag = "eyes"

        def stroke(pts, f=0.53, **kw):
            p = np.array(pts, float).reshape(-1, 2)
            p = p * [w * s, h] + [x, y]
            self.line(p, f, **kw)

        if mood == "wink":
            stroke([-0.85, 0.14, -0.21, -0.37, 0.45, -0.5, 1, -0.18, 1.16, -0.32], 0.78)
            stroke([-0.5, -0.11, 0.29, -0.36, 0.97, -0.15], 0.71)
            stroke([0.66, -0.4, 1.12, -0.62], 0.55)
            stroke([-0.34, 0.3, 0.2, 0.18, 0.65, 0.26], 0.21)
            stroke([-0.96, -1.33, -0.1, -1.87, 0.94, -1.61], 0.44)
            return
        sharp = mood == "sharp"
        top = (
            [-0.96, -0.27, -0.4, -0.62, 0.28, -0.85, 0.78, -0.99, 1.15, -1.26]
            if sharp
            else [-0.96, -0.04, -0.65, -0.51, -0.11, -0.97, 0.49, -1.03, 0.87, -0.8, 1.07, -0.86]
        )
        stroke(top, 0.84)
        if self.level > 0:
            if sharp:
                stroke([-0.69, -0.36, 0.19, -0.66, 0.87, -0.86, 1.18, -1.3], 0.66)
                stroke([0.87, -0.96, 0.92, -0.49, 0.8, -0.2], 0.51)
            else:
                for u in [0, 0.1, 0.19]:
                    stroke(
                        [
                            -0.62,
                            -0.47 + u * 0.45,
                            0.07,
                            -0.98 + u,
                            0.55,
                            -0.96 + u,
                            0.92,
                            -0.67 + u,
                            1.17,
                            -1 + u,
                        ],
                        0.75,
                    )
                stroke([0.71, -0.9, 0.94, -0.33, 0.86, 0.17], 0.6)
                for i in range(3):
                    stroke([0.63 + i * 0.14, -0.84 + i * 0.17, 1.05 + 0.1 * i, -1.24 + 0.23 * i], 0.49)
                stroke([-0.64, -0.87, -0.14, -1.28, 0.35, -1.33], 0.34)
        stroke([-0.51, 0.67, -0.16, 0.83, 0.43, 0.73, 0.79, 0.38], 0.39)
        stroke([0.52, 0.69, 0.72, 0.78], 0.34)
        if self.level:
            stroke([-0.53, 0.89, -0.1, 1.00, 0.24, 0.95], 0.18)
        dx = w * gaze
        cx = x + dx
        cy = y - (0.07 if not sharp else 0.15) * h
        rx = w * (0.40 if sharp else 0.51)
        ry = h * (0.81 if sharp else 0.91)
        self.arc(cx, cy, rx, ry, 0.64, 199, 0)
        self.arc(cx, cy, rx, ry, 0.73, 195, 327)
        self.arc(cx, cy - 0.1, rx * 0.84, ry * 0.86, 0.29, 20, 142)
        if self.level:
            # Leave a catchlight in the untouched paper. Shade by many actual up/down movements.
            self.tag = "iris"
            for i, u in enumerate(np.linspace(-0.92, 0.92, 21)):
                root = (1 - u * u) ** 0.5
                t = -root + 0.07
                b = min(root - 0.02, 0.19 + (0.56 if abs(u) < 0.36 else 0) - 0.28 * abs(u))
                if abs(u) < 0.4:
                    b = min(0.63, root)
                X = cx + u * rx
                space = ((u + 0.35) / 0.35) ** 2
                spans = [(t, b)]
                if space < 1:
                    a = 0.292 * (1 - space) ** 0.5
                    spans = [(t, -0.37 - a), (-0.37 + a, b)]
                for start, end in spans:
                    if end - start > 0.045:
                        self.line(
                            [X, cy + ry * start, X - 0.26, cy + ry * end],
                            0.78 if abs(u) < 0.43 else 0.54,
                            taper=0.35,
                            rough=0.5,
                        )
            self.arc(cx - 0.35 * rx, cy - 0.37 * ry, rx * 0.32, ry * 0.272, 0.25, 8, 350)
            self.arc(cx, cy + 0.08 * ry, rx * 0.38, ry * 0.5, 0.53, -44, 154)
            for a in np.linspace(0.24, 2.87, 12):
                self.line(
                    [
                        cx + 0.76 * rx * cos(a),
                        cy + 0.81 * ry * sin(a),
                        cx + 0.52 * rx * cos(a),
                        cy + 0.57 * ry * sin(a),
                    ],
                    0.22,
                    rough=0.55,
                )
            self.tag = "brows"
        if sharp:
            stroke([-1, -1.05, -0.41, -1.28, 0.37, -1.96, 0.98, -2.24], 0.68)
            stroke([-0.89, -1.03, -0.09, -1.31, 0.67, -2.05], 0.57)
        else:
            stroke([-0.92, -1.97, -0.3, -2.31, 0.48, -2.48, 1.04, -2.18], 0.49)
            stroke([-0.77, -1.91, -0.15, -2.26, 0.61, -2.41], 0.33)

    def face(self, mood):
        self.tag = "contour"
        b = self.turn
        self.line(
            [
                35,
                60,
                35,
                72,
                36,
                80,
                41,
                90,
                56 + b * 0.65,
                103,
                69 + b,
                109,
                76 + b,
                107,
                91 + b * 0.3,
                98,
                101,
                88,
            ],
            0.71,
        )
        self.line([36, 78, 37, 85, 43, 93, 57 + b * 0.7, 104], 0.3)
        self.line([99, 74, 105, 69, 110, 70, 110, 78, 106, 85, 99, 89, 96, 88], 0.56)
        self.line([102, 76, 107, 73, 108, 77, 104, 81, 102, 86], 0.35)
        self.line([99, 83, 103, 81, 102, 78], 0.52)
        self.arc(102, 88, 1.45, 1.53, 0.64)
        if self.level > 1:
            self.hatch([101, 85], [106, 82], [0.7, 2, -2, 3], 5, 0.26)
        self.eye(50 + b * 0.76, 73, 9.6 + b * 0.14, 6.75 if mood != "sharp" else 5.7, -1, mood)
        self.eye(
            84 + b * 0.72, 73, 10.8, 7.0 if mood != "sharp" else 5.9, 1, "open" if mood == "wink" else mood
        )
        self.tag = "expression"
        x = 68 + b * 1.35
        self.line([x + 0.9, 78, x - 0.1, 82, x - 1.6, 84, x + 0.67, 85.1], 0.33)
        self.line([x + 1.5, 85.5, x + 2.42, 85], 0.38)
        if self.level == 2:
            self.hatch([x - 0.6, 84.5], [x + 0.9, 85], [1.4, -2], 4, 0.18)
        m = 69 + b
        if mood == "wink":
            self.line([m - 7, 92, m - 3, 92.9, m + 4, 92.3, m + 10, 90], 0.63)
            self.line([m - 6, 92.5, m - 2, 98.5, m + 2, 99.5, m + 6, 96, m + 9.8, 90.7], 0.56)
            self.line([m - 3, 97, m + 1, 96, m + 5, 96.6], 0.4)
            self.hatch([m - 5, 93], [m + 8, 91.6], [1.5, 1.6, -1, 2.5], 18, 0.39)
        elif mood == "sharp":
            self.line([m - 6, 94, m - 0.7, 93.4, m + 6, 94.2], 0.45)
            self.line([m + 6.7, 94, m + 8, 94.7], 0.39)
            self.line([m - 1, 97.2, m + 3, 97], 0.25)
        else:
            self.line([m - 6.9, 93, m - 3.2, 93.7, m + 0.3, 93.7], 0.42)
            self.line([m + 1, 93.65, m + 6, 92.6, m + 9.4, 91.1], 0.55)
            self.line([m + 9, 91, m + 10, 91.8], 0.37)
            self.line([m - 1.9, 96.7, m + 3, 96], 0.29)
        if self.level:
            self.hatch([41, 83], [51, 84], [-1.8, 2.1, -1.4, 2.5], 6, 0.24)
            self.hatch([77, 84], [90, 82], [-1.6, 2.6, -2.1, 3.2], 9, 0.25)

    def lock(self, p, q, f=0.62, dark=False):
        self.line(p, f)
        self.line(q, f * 0.89)
        if self.level >= 2:
            a = np.array(p).reshape(-1, 2)
            b = np.array(q).reshape(-1, 2)
            if a.shape == b.shape:
                for t in [0.09, 0.18, 0.3, 0.5] if dark else [0.22]:
                    v = a * (1 - t) + b * t
                    self.line(v, 0.24 if dark else 0.22, tempo=1.12)

    def bob(self):
        self.tag = "fringe"
        self.lock([71, 25, 63, 36, 59, 52, 61, 68], [84, 26, 81, 39, 73, 55, 61, 68], dark=True)
        self.lock([66, 33, 56, 47, 43, 58, 34, 62], [61, 33, 49, 40, 40, 52, 34, 62])
        self.lock([60, 46, 55, 58, 47, 64], [54, 50, 51, 58, 47, 64])
        self.lock([79, 42, 79, 53, 88, 65], [86, 39, 84, 54, 88, 65])
        self.lock([82, 30, 87, 47, 96, 66, 92, 86], [89, 29, 97, 42, 103, 60, 92, 86], dark=True)
        self.lock([35, 52, 35, 64, 36, 76, 38, 88], [32, 51, 29, 61, 32, 77, 38, 88], dark=True)
        self.tag = "hair"
        self.line([29, 73, 24, 58, 28, 40, 38, 25, 57, 16, 74, 15, 89, 20], 0.7)
        self.line([42, 23, 56, 18, 69, 16, 83, 20], 0.29)
        self.line([78, 17, 90, 18, 102, 27, 112, 45, 112, 68], 0.68)
        self.line([74, 22, 67, 13, 59, 10, 54, 12, 54, 16], 0.5)
        self.line([77, 22, 85, 13, 98, 12], 0.4)
        self.lock([29, 42, 20, 69, 25, 90, 20, 103], [32, 72, 39, 84, 34, 97, 20, 103], dark=True)
        self.lock([32, 76, 32, 99, 26, 108], [39, 85, 38, 99, 26, 108])
        self.lock([36, 98, 39, 106, 55, 113], [39, 87, 46, 98, 55, 113], dark=True)
        self.lock([110, 45, 119, 70, 116, 97, 126, 107], [108, 82, 108, 94, 113, 104, 126, 107])
        self.lock([111, 84, 109, 100, 118, 113], [103, 87, 103, 101, 118, 113], dark=True)
        self.lock([104, 94, 97, 107, 82, 111], [97, 91, 93, 102, 82, 111], dark=True)
        self.line([37, 89, 44, 106, 39, 114], 0.44)
        self.line([97, 96, 97, 108, 105, 115], 0.51)
        if self.level >= 2:
            for p in [
                [29, 47, 42, 29, 59, 22],
                [42, 41, 49, 32, 63, 24],
                [50, 38, 60, 26, 72, 21],
                [69, 43, 76, 31, 75, 26],
                [88, 23, 101, 36, 106, 50],
                [97, 28, 110, 49, 107, 66],
                [30, 52, 22, 62, 19, 83],
                [115, 57, 122, 77, 121, 92],
                [35, 30, 23, 42, 21, 56],
                [92, 89, 88, 98, 84, 103],
            ]:
                self.line(p, 0.31)
            self.hatch([41, 94], [52, 105], [-0.6, 4, 0.3, 4], 10, 0.25)
            self.hatch([86, 102], [98, 92], [2, 5, 1, 8], 13, 0.32)
            self.hatch([71, 51], [74, 43], [-7, 11, -3, 6], 6, 0.2)
            self.hatch([92, 58], [96, 66], [2, 4, -1, 6], 7, 0.34)
        self.tag = "ornament"
        self.star(102, 54, 7, 14, 0.7, 5)
        self.star(102, 54, 4, 14, 0.33, 5)
        self.line([99, 62, 107, 58, 108, 59, 100, 64, 99, 62], 0.6, corner=True)
        self.line([101, 66, 109, 62], 0.58)
        self.line([102, 90, 102, 94], 0.43)
        self.star(102, 98, 4, 0, 0.52)

    def sailor(self):
        self.tag = "neck"
        self.line([55, 103, 55, 111, 52, 117, 40, 121], 0.63)
        self.line([85, 101, 85, 114, 91, 119, 103, 122], 0.58)
        self.line([56, 115, 61, 119, 64, 125], 0.32)
        self.line([83, 113, 78, 120, 74, 125], 0.32)
        self.line([55, 105, 64, 114, 72, 113, 84, 106], 0.29)
        if self.level:
            for t in np.linspace(57, 83, 20):
                y = np.interp(t, [50, 58, 63, 69, 80, 84], [103, 108.4, 109.6, 108.5, 103.6, 101])
                self.line([t, y, t - 2.2, y + np.interp(t, [56, 65, 83], [2.7, 5.2, 3.3])], 0.24)
        self.tag = "collar"
        self.line([43, 119, 56, 126, 69, 141, 82, 127, 96, 120], 0.61)
        self.line([60, 130, 71, 129, 81, 128], 0.47)
        self.line([43, 116, 31, 122, 20, 133, 42, 136, 61, 145], 0.69)
        self.line([96, 116, 110, 120, 121, 129, 97, 135, 78, 145], 0.66)
        self.line([37, 121, 27, 131, 46, 134, 64, 143], 0.36)
        self.line([100, 119, 114, 127, 96, 132, 76, 143], 0.37)
        self.line([23, 133, 15, 138, 10, 154], 0.56)
        self.line([118, 131, 123, 135, 129, 148], 0.57)
        self.line([27, 142, 31, 148, 31, 156], 0.34)
        self.line([113, 139, 109, 144, 108, 151], 0.43)
        self.line([61, 143, 69, 141, 77, 143, 74, 151, 65, 152, 61, 143], 0.62)
        self.line([62, 144, 47, 142, 43, 152, 48, 156, 65, 149], 0.52)
        self.line([76, 144, 91, 139, 96, 151, 91, 154, 75, 149], 0.51)
        self.line([64, 151, 58, 158], 0.4)
        self.line([74, 151, 80, 158], 0.42)
        if self.level == 2:
            self.hatch([27, 130], [42, 118], [5, 1, 10, 6], 13, 0.22)
            self.hatch([101, 119], [112, 127], [-6, 3, -9, 3], 10, 0.24)
            self.hatch([48, 145], [58, 145], [4, 4, 3, 2], 7, 0.29)
            self.hatch([78, 145], [91, 142], [2, 2, 3, 5], 8, 0.27)


def make(level=2):
    p = Sketch(27, -6, -5.8, level)
    if level < 2:
        p.guides()
    p.face("open")
    p.bob()
    p.sailor()
    p.avoid(("fringe", "hair"), [(102, 54, 6.5, 6.5), (102, 98, 4.3, 4.3), (102, 88, 2, 2)])
    if level == 2:
        p.star(17, 45, 5, 12, 0.5)
        p.star(12, 54, 2, -6, 0.34)
        p.star(126, 72, 5, 5, 0.42)
        p.arc(23, 29, 1.5, 1.6, 0.51)
    return p


if __name__ == "__main__":
    from ink import draw

    draw(make(), "nova")
