"""Magnified finger-only experiment inset with a true 1 mm reference."""

from reel import *
from micro import photo


def create():
    s = Stage(20)
    s.load("nova")
    x = np.load("runs/micro.npz")["frames"]
    s.frames = x
    s.paper = Paper(x, s.ppm)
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
        "1920x1080",
        "-r",
        "24",
        "-i",
        "-",
        "-i",
        "build/bench.wav",
        "-af",
        "afade=t=in:d=0.35,afade=t=out:st=11:d=1",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "7500k",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "48",
        "-c:a",
        "aac",
        "-t",
        "12",
        "-movflags",
        "faststart",
        "output/Only_fingers.mp4",
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for i in range(288):
            k = min(len(x) - 1, int(i * 2.5))
            f = x[k]
            im = blank()
            im.paste(s.render(k, (924, H), 92, up * 26 + sx * 4, 53, -112, 0, 0.98), (0, 0))
            rect(im, (0, 0, 393, 94), navy)
            label(im, 36, 28, "¼×   /   CONTACT", 29, pale, "d")
            label(im, 987, 56, "GRAPHITE   /   FINGER TEST", 24, green, "d")
            label(im, 982, 113, "Five strokes at 3.3 mm", 79, pale, "h")
            label(im, 988, 246, "The forearm and wrist stay fixed.", 33, pale, "m")
            im.paste(photo(x, k + 1).resize((860, 505), Image.Resampling.LANCZOS), (987, 349))
            rect(im, (1027, 814, 1233, 820), navy)
            label(im, 1251, 801, "1 mm", 22, navy, "d")
            label(im, 988, 906, "TIP LOAD", 20, green, "d")
            label(im, 988, 944, "%.2f N" % f[35], 44, pale, "h")
            label(im, 1312, 906, "MOTION", 20, green, "d")
            label(im, 1312, 944, "Thumb, index and middle", 39, pale, "b")
            rect(im, (0, H - 7, W * min(1, i / 242), H), red)
            if i == 186:
                im.resize((960, 540)).save("build/benchfilm.png")
            encoder.stdin.write(im.tobytes())
    assert encoder.returncode == 0


if __name__ == "__main__":
    create()
