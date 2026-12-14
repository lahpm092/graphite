"""Edit directly from the 240 Hz mechanical traces. Cards contain no extra portrait marks."""

import sys, subprocess
from camera import *
from PIL import ImageDraw, ImageFont
from functools import lru_cache

W, H, FPS = 1920, 1080, 24
total = 96
navy = (18, 42, 45)
pale = (246, 241, 226)
green = (144, 218, 197)
red = (247, 103, 63)
dark = (25, 57, 58)
scores = json.load(open("review.json"))["scores"]
stats = json.load(open("runs/pages.json"))


@lru_cache(None)
def font(size, kind="b"):
    path, idx = {
        "b": ("Avenir Next.ttc", 0),
        "m": ("Avenir Next.ttc", 5),
        "h": ("Avenir Next Condensed.ttc", 8),
        "i": ("Avenir Next Condensed.ttc", 9),
        "d": ("Menlo.ttc", 1),
        "r": ("Avenir Next.ttc", 7),
        "it": ("Avenir Next.ttc", 4),
    }[kind]
    return ImageFont.truetype("/System/Library/Fonts/" + path, size, index=idx)


def label(im, x, y, t, size=25, fill=navy, kind="b", anc="la", leading=4):
    d = ImageDraw.Draw(im)
    d.multiline_text((round(x), round(y)), t, font=font(size, kind), fill=fill, anchor=anc, spacing=leading)


def rect(im, box, color):
    ImageDraw.Draw(im).rectangle(tuple(map(int, box)), fill=color)


def line(im, points, fill, width):
    ImageDraw.Draw(im).line(points, fill, width, joint="curve")


def smooth(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def blank(color=navy):
    return Image.new("RGB", (W, H), color)


def trim(im, t, light=False):
    col = dark if light else pale
    label(im, 68, 44, "G  /  01", 25, col, "d")
    rect(im, (68, 84, 165, 89), red)
    if not light:
        label(im, 1850, 46, "GRAPHITE     +     MOTION STUDIES", 21, col, "d", "ra")
    rect(im, (0, H - 7, W * t / total, H), red)


def section(im, num, tag, y=145):
    label(im, 67, y, "%02d    /    %s" % (num, tag), 25, green, "d")


def number(im, x, y, val, unit):
    label(im, x, y, val, 80, pale, "h")
    t = font(80, "h").getlength(val)
    label(im, x + t + 17, y + 43, unit, 25, green, "d")


def score(im, k, x=66, y=796, scale=1):
    s = "%g" % scores[k][0]
    label(im, x, y, s, int(145 * scale), red, "i")
    t = font(int(145 * scale), "i").getlength(s)
    label(im, x + t + 18, y + int(74 * scale), "/ 10", int(51 * scale), pale, "h")
    if scale >= 0.9:
        label(im, x + 3, y + 173, "INDEPENDENT REVIEW", 20, green, "d")


def meter(im, x, y, value, limit=1, w=375):
    rect(im, (x, y, x + w, y + 7), (56, 84, 82))
    if value > 0:
        rect(im, (x, y, x + w * min(value / limit, 1), y + 7), red)


@lru_cache(8)
def still(name, w=728):
    a = Image.open("output/" + name + ".png")
    return a.resize((w, round(w * 164 / 140)), Image.Resampling.LANCZOS)


def side(im, split, title, body, tag, idx):
    rect(im, (0, 0, split, H - 1), navy)
    section(im, idx, tag)
    label(im, 62, 217, title, 102, pale, "h", leading=-13)
    label(im, 68, 497, body, 33, pale, "m", leading=8)


def frame(s, t):
    if t < 4:
        s.load("nova")
        k = int(5865 + 240 * t)
        anchor = s.frames[6223, 29:32]
        z = smooth(t / 4)
        center = anchor + up * 19 - sx * (21 - z * 4) - sy * 4
        im = s.render(k, (W, H), 149 - 10 * z, center, 51, -73 + 5 * z)
        trim(im, t, True)
        label(im, 72, 252, "A SIMULATED HAND", 32, navy, "d")
        label(im, 47, 279, "GRAPHITE", 200, navy, "i")
        rect(im, (75, 524, 382, 538), red)
        label(im, 71, 585, "From first contact\nto a manga portrait", 53, navy, "b", leading=-3)
        return im, k
    if t < 10:
        u = (t - 4) / 6
        s.load("nova")
        k = 0
        # Isolated rotation demonstration. No drawing in this shot.
        f = s.frames[k].copy()
        s.frames[k, 26:29] = 0
        g = s.frames[k, :26]
        g[:] = 0
        g[3:8] = [41, 17, 26, 6, 6]
        g[[8, 12, 16, 20]] = [8, 2, -6, -15]
        g[0] = -90 + 175 * smooth(u * 1.48)
        if u > 0.67:
            g[:] += (f[:26] - g[:]) * smooth((u - 0.67) / 0.33)
        angle = float(g[0])
        im = s.render(
            0,
            (W, H),
            730,
            np.array([0.0, -108.0, 4.0]) + sy * 0 + np.array([19.0, 0.0, 0.0]),
            10,
            -46,
            5,
            blank=True,
        )
        s.frames[k] = f
        trim(im, t)
        label(im, 68, 133, "The radius turns around the ulna", 70, pale, "h")
        label(im, 68, 229, "26 joint angles    /    Right hand    /    Range demonstration", 26, green, "d")
        label(im, 68, 846, ("SUPINATION" if angle < 0 else "PRONATION"), 23, green, "d")
        label(im, 66, 877, "%02.0f°" % abs(angle), 80, pale, "h")
        label(im, 1850, 868, "The wrist bends. The forearm turns.", 37, pale, "b", "ra")
        label(im, 1850, 928, "TEAL   RADIUS       IVORY   ULNA", 24, green, "d", "ra")
        return im, -1
    if t < 15:
        s.load("nova")
        k = int(7396 + 240 * (t - 10))
        f = s.frames[k]
        heat = smooth((t - 10.7) * 1.45)
        center = s.frames[7850, 29:32] + sx * 8 + up * 28 - sy * 1.8
        im = blank()
        im.paste(s.render(k, (1240, H), 119, center, 45, -125 + (t - 10) * 6, 0, heat), (680, 0))
        section(im, 1, "THE GRIP")
        label(im, 62, 206, "Three pads,\none pencil", 99, pale, "h", leading=-11)
        label(im, 68, 483, "The thumb web supports\nthe shaft farther up.", 33, pale, "m", leading=5)
        label(im, 68, 671, "PAD COMPRESSION     /     mm", 24, green, "d")
        for i, name in enumerate(["Thumb", "Index", "Middle"]):
            val = f[36 + i]
            label(im, 68, 745 + 74 * i, name, 29, pale, "b")
            meter(im, 208, 768 + 74 * i, val, 1.9, 228)
            label(im, 479, 746 + 74 * i, "%.2f" % val, 29, pale, "d")
        label(im, 67, 49, "G  /  01", 25, pale, "d")
        label(im, 1860, 46, "1×   /   CONTACT VIEW", 24, navy, "d", "ra")
        rect(im, (0, H - 7, W * t / total, H), red)
        return im, k
    studies = [
        (
            15,
            21,
            "touch",
            "First contact",
            "The arm moves.\nThe pencil stays down\nbetween features.",
            "ARM ONLY",
        ),
        (
            21,
            27,
            "lift",
            "Separate\nstrokes",
            "The hand rises between\nmarks. The guide lines\nare intentional.",
            "LIFT",
        ),
        (
            27,
            35,
            "wrist",
            "A face\nemerges",
            "Wrist turns and advance\nplanning help the hand\nfollow the contours.",
            "FIRST PASS AT 5",
        ),
        (
            41,
            48,
            "contour",
            "A new\nsilhouette",
            "Finger motion joins in.\nAn authored plan adds a\nhead tilt and hair locks.",
            "TRIPOD",
        ),
    ]
    for i, (ta, tb, n, title, body, tag) in enumerate(studies):
        if ta <= t < tb:
            m = s.load(n)
            duration = (tb - ta) - 1.55
            v = min(1, (t - ta) / duration)
            k = min(m - 1, int(m * v))
            im = blank()
            x = 633
            # Keep the sheet fixed. When the study ends, expose its whole surface.
            size = (W - x, H)
            pan = smooth((t - ta - duration) * 1.8)
            span = 181 if i < 2 else 217
            center = sx * (16 - 16 * pan) + sy * (9 if i < 2 else 0)
            view = s.render(k, size, span, center, -9, -3, 0)
            if v == 1:
                free = s.render(k, size, span, center, -9, -3, 3)
                view = Image.blend(view, free, smooth((t - ta - duration) * 3.5))
            im.paste(view, (x, 0))
            side(im, x, title, body, tag, 2 + i)
            label(im, 68, 49, "G  /  01", 25, pale, "d")
            if v >= 0.78:
                score(im, n)
            else:
                label(im, 68, 837, "PENCIL FORCE", 23, green, "d")
                number(im, 66, 863, "%.2f" % s.frames[k, 35], "N")
            label(
                im,
                1853,
                44,
                "%.1f×   /   %d STROKES" % (stats[n]["seconds"] / duration, stats[n]["strokes"]),
                23,
                navy,
                "d",
                "ra",
            )
            rect(im, (0, H - 7, W * t / total, H), red)
            return im, k if v < 1 else -1
    if t < 41:
        im = blank()
        trim(im, t)
        label(im, 66, 128, "Same 27 strokes. Three controllers.", 78, pale, "h")
        for j, (name, tag) in enumerate(
            [("lab0", "Arm only"), ("lab1", "With lift"), ("lab4", "Full control")]
        ):
            a = still(name, 501)
            x = 69 + j * 614
            im.paste(a, (x, 270))
            label(im, x, 878, tag, 35, pale)
            label(im, x, 941, "%.3f mm  /  TIP RMS" % stats[name]["xy_rms_mm"], 24, green, "d")
        return im, -1
    if t < 53:
        s.load("nova")
        k = int(18900 + (t - 48) * 282)
        im = blank()
        im.paste(
            s.render(
                k, (1160, H), 220, s.frames[19605, 29:32] + sx * 55 - sy * 28, 33, -38 + (t - 48) * 4, 2
            ),
            (760, 0),
        )
        rect(im, (0, 0, 760, H), navy)
        label(im, 68, 51, "G  /  01", 25, pale, "d")
        section(im, 6, "PROGRAM SEARCH")
        label(im, 64, 211, "12,801 trials", 91, pale, "h")
        label(
            im,
            68,
            377,
            "The RTX tested rules for lift,\nlead and pressure on practice\nstrokes. No neural network.",
            34,
            pale,
            "m",
            leading=8,
        )
        label(im, 68, 665, "HELD-OUT DRILL    /    TIP RMS", 24, green, "d")
        label(im, 65, 737, "2.42", 79, pale, "h")
        line(im, [(245, 798), (315, 798)], red, 6)
        line(im, [(296, 779), (315, 798), (296, 817)], red, 6)
        label(im, 362, 737, "0.014 mm", 79, pale, "h")
        label(im, 68, 902, "Error against the simulated target", 29, pale, "m")
        rect(im, (0, H - 7, W * t / total, H), red)
        return im, k
    # Drawings use the full controller. Nova gets a real-time insert.
    if 59 <= t < 64:
        s.load("nova")
        k = int(7350 + 240 * (t - 59))
        c = s.frames[8163, 29:32] + up * 11 - sx * 3
        im = s.render(k, (W, H), 85, c, 48, -86 + (t - 59) * 3)
        rect(im, (0, 0, 492, 103), navy)
        label(im, 42, 33, "1×    /    IRIS DETAIL", 28, pale, "d")
        rect(im, (0, H - 7, W * t / total, H), red)
        return im, k
    if t < 88:
        if t < 73:
            name = "nova"
            ta = 53
            tb = 73
            m = s.load(name)
            if t < 59:
                k = int(7350 * (t - 53) / 6)
                speed = 7350 / 6 / 240
            else:
                k = int(8550 + (m - 8551) * min(1, (t - 64) / 7.6))
                speed = (m - 8551) / 7.6 / 240
        else:
            name = "squall" if t < 80.5 else "peach"
            ta, tb = (73, 80.5) if name == "squall" else (80.5, 88)
            m = s.load(name)
            k = int((m - 1) * min(1, (t - ta) / 6.1))
            speed = (m - 1) / 6.1 / 240
        pan = smooth((t - tb + 1.4) * 1.4)
        center = sx * (15 - 50 * pan) - sy * 1
        im = s.render(k, (W, H), 339, center, -12, 0, 0)
        if t > tb - 1.4:
            reveal = s.render(k, (W, H), 339, center, -12, 0, 3)
            a = smooth((t - (tb - 1.4)) * 4)
            im = Image.blend(im, reveal, a)
        rect(im, (0, 0, 404, H), navy)
        label(im, 47, 60, "G  /  01", 25, pale, "d")
        label(im, 46, 207, "STUDY   /   0" + str(1 + ["nova", "squall", "peach"].index(name)), 24, green, "d")
        label(im, 40, 263, name.upper(), 91, pale, "i")
        label(im, 47, 414, "%d strokes" % stats[name]["strokes"], 30, pale, "m")
        label(im, 47, 465, "%.1f× replay" % speed, 30, pale, "m")
        label(im, 47, 669, "CONTACT", 23, green, "d")
        meter(im, 47, 727, s.frames[k, 35], 0.8, 280)
        if t > tb - 2:
            score(im, name, 43, 782, 0.81)
        else:
            label(im, 45, 793, "%.2f N" % s.frames[k, 35], 59, pale, "h")
            label(im, 47, 912, "TIP FORCE", 22, green, "d")
        rect(im, (0, H - 7, W * t / total, H), red)
        return im, k if k < m - 1 else -1
    im = blank()
    trim(im, t)
    label(im, 66, 114, "Three portraits from one grip", 78, pale, "h")
    label(im, 1849, 173, "INDEPENDENT VISUAL REVIEW", 23, green, "d", "ra")
    for j, name in enumerate(["nova", "squall", "peach"]):
        w = 537
        x = 68 + 619 * j
        y = 254 + round(35 * (1 - smooth((t - 88 - j * 0.11) * 2.8)))
        im.paste(still(name, w), (x, y))
        label(im, x, y + 650, name.capitalize(), 39, pale, "b")
        label(im, x + w, y + 640, "%g / 10" % scores[name][0], 55, green, "h", "ra")
    label(im, 68, 993, "5 / 10   =   a decent first manga sketch by a junior high beginner", 25, pale, "m")
    return im, -1


def proof():
    s = Stage()
    tiles = [0, 2, 3.5, 4.5, 7.5, 11, 17, 20, 25.8, 34, 37, 44, 50, 55, 61, 69, 79.8, 84, 92]
    for t in tiles:
        im, _ = frame(s, t)
        im.resize((768, 432), Image.Resampling.LANCZOS).save("build/shot%g.jpg" % t, quality=95)


def export():
    s = Stage()
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "9700k",
        "-pix_fmt",
        "yuv420p",
        "-allow_sw",
        "0",
        "-g",
        "48",
        "build/silent.mp4",
    ]
    t0 = time.perf_counter()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        times = []
        for j in range(total * FPS):
            im, k = frame(s, j / FPS)
            if k >= 0:
                f = s.frames[k]
                speed = np.linalg.norm(f[29:31] - s.frames[max(0, k - 1), 29:31]) * 240
                a = s.frames[max(0, k - 4) : k + 5, 35].mean()
                times.append((a, speed))
            else:
                times.append((0, 0))
            enc.stdin.write(im.tobytes())
            if j % 240 == 0:
                print(j, "of", total * FPS, round(time.perf_counter() - t0, 1), "s", flush=True)
    assert enc.returncode == 0
    np.save("build/soundtrack.npy", np.array(times))


if __name__ == "__main__":
    if "export" in sys.argv:
        export()
    else:
        proof()
