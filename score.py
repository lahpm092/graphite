"""Original electronic chamber score and Foley derived from tip load and sliding speed."""

import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io.wavfile import write
from math import pi

sr = 48000
duration = 96
beat = 0.6
N = sr * duration
rand = np.random.default_rng(719)
mix = np.zeros((N, 2), np.float32)


def place(w, t, g, pan=0):
    i = int(t * sr)
    if i >= N:
        return
    z = min(len(w), N - i)
    for j in range(2):
        mix[i : i + z, j] += w[:z] * g * np.sqrt(0.5 + (j - 0.5) * pan)


def key(t, n, level=0.09, tail=1.6, pan=0, bell=False):
    f = 440 * 2 ** ((n - 69) / 12)
    a = np.arange(int(sr * tail)) / sr
    w = 2 * pi * f * a
    amp = (1 - np.exp(-a / 0.007)) * np.exp(-3.9 * a / tail) * np.minimum(1, (tail - a) / 0.12)
    tone = (
        np.sin(w + 0.4 * np.sin(2.001 * w) * np.exp(-a * 6))
        + 0.23 * np.sin(2.003 * w) * np.exp(-a * 4)
        + 0.10 * np.sin(3.017 * w) * np.exp(-a * 9)
    )
    if bell:
        tone += 0.36 * np.sin(w * 4.006) * np.exp(-a * 5) + 0.13 * np.sin(6.18 * w) * np.exp(-a * 9)
    place(tone * amp, t, level, pan)


def brush(t, g):
    a = np.arange(int(sr * 0.16)) / sr
    b = rand.normal(size=len(a))
    q = sosfilt(butter(2, 4600, fs=sr, btype="highpass", output="sos"), b)
    place(q * np.exp(-37 * a) * np.minimum(1, a * 150), t, g, 0.39)


def kick(t):
    a = np.arange(int(sr * 0.32)) / sr
    place(
        np.sin(2 * pi * (53 * a + 1.42 * (1 - np.exp(-33 * a)))) * np.exp(-15 * a) * np.minimum(1, a * 420),
        t,
        0.12,
    )


def rim(t):
    a = np.arange(int(sr * 0.19)) / sr
    b = np.sin(a * 2 * pi * 864) + np.sin(a * 2 * pi * 1286) * 0.54 + rand.normal(size=len(a)) * 0.52
    place(b * np.exp(-54 * a) * np.minimum(1, a * 540), t, 0.041, -0.31)


progressions = [
    (38, [54, 57, 61, 64]),
    (37, [52, 57, 59, 64]),
    (35, [54, 57, 62, 66]),
    (33, [52, 55, 59, 61]),
    (31, [54, 57, 59, 62]),
    (30, [52, 57, 61, 64]),
    (28, [52, 55, 59, 62]),
    (33, [52, 55, 59, 62]),
]
phrases = [
    [(0, 76), (0.75, 78), (1.5, 81), (2.75, 73)],
    [(0.5, 71), (1.5, 69), (2.5, 73)],
    [(0, 74), (1, 78), (1.75, 76), (3, 73)],
    [(0, 71), (2.5, 69)],
    [(0, 71), (0.75, 74), (1.5, 78), (3, 81)],
    [(0.5, 80), (1.5, 76), (2.5, 73)],
    [(0, 71), (1, 69), (1.75, 67), (2.5, 71)],
    [(1.5, 69), (2.5, 73), (3, 76)],
]
for measure in range(40):
    t = measure * 4 * beat
    i = measure % 8
    b, ch = progressions[i]
    if measure == 39:
        b, ch = progressions[0]
    soft = 0.78 if measure < 4 else 1
    for j, n in enumerate(ch):
        key(t + 0.024 * j, n, 0.051 * soft, 2.9, (j - 1.5) * 0.32)
        if measure > 4 and measure < 38:
            key(t + beat * (2.47 + 0.022 * j), n, 0.026, 1.35, -(j - 1.5) * 0.36)
    key(t, b, 0.113 * soft, 2.55)
    if 5 <= measure < 38:
        key(t + beat * 2, b + 7, 0.063, 1.17)
    if measure in (
        0,
        1,
        5,
        6,
        7,
        10,
        11,
        13,
        14,
        15,
        20,
        21,
        22,
        23,
        24,
        25,
        27,
        28,
        29,
        30,
        31,
        32,
        33,
        34,
        35,
        36,
        37,
        38,
    ):
        for j, (q, n) in enumerate(phrases[i]):
            key(t + q * beat + 0.011, n, 0.058, 1.55, 0.24 * np.sin(i + j), True)
    if 6 <= measure <= 36:
        for q in [0, 2.5]:
            kick(t + beat * q)
        for q in [1, 3]:
            rim(t + q * beat + 0.013)
        for q in range(8):
            brush(t + q * 0.5 * beat + (q % 2) * 0.021, 0.013 if q % 2 == 0 else 0.023)
    if measure == 39:
        for j, n in enumerate((69, 73, 76, 81, 86)):
            key(t + 0.137 * j, n, 0.046, 1.96, 0.2, True)
# Short channel-crossing delays keep the keys out of the center.
for delay, g in [(0.147, 0.123), (0.277, 0.071), (0.413, 0.036)]:
    i = round(delay * sr)
    mix[i:] += mix[:-i, ::-1] * g


def graphite():
    data = np.load("build/soundtrack.npy")
    if "micro" in __import__("sys").argv:
        x = np.load("runs/micro.npz")["frames"]
        i = np.clip((np.arange(duration * 24) * 2.5).astype(int), 0, len(x) - 1)
        data = np.c_[x[i, 35], np.linalg.norm(x[i, 29:31] - x[np.maximum(i - 1, 0), 29:31], axis=1) * 1800]
    for i in range(duration):
        x = i * sr
        u = (x + np.arange(sr)) / sr * 24
        f, v = [np.interp(u, np.arange(len(data)), c) for c in data.T]
        gain = np.clip(f * 2, 0, 1) ** 0.78 * np.clip(v / 115, 0, 1) ** 0.65
        noise = rand.normal(size=sr)
        sound = sosfilt(butter(2, [1300, 6500], fs=sr, btype="bandpass", output="sos"), noise)
        sound += sosfilt(butter(2, [610, 1280], fs=sr, btype="bandpass", output="sos"), noise) * 0.64
        amp = 0.064 if i < 4 or 59 <= i < 64 else 0.040
        place(sound * gain, i, amp, 0.03)
        for j in np.where((f[1:] > 0.09) & (f[:-1] <= 0.09))[0]:
            a = np.arange(sr // 16) / sr
            place(
                (np.sin(a * 2 * pi * 463) + np.sin(a * 2 * pi * 809) * 0.48) * np.exp(-105 * a),
                i + j / sr,
                0.026,
                0.08,
            )


graphite()
mix[: sr // 12] *= np.linspace(0, 1, sr // 12)[:, None]
mix[-sr:] *= np.linspace(1, 0, sr)[:, None] ** 1.7
mix = np.tanh(mix * 1.95)
print("peak", np.max(abs(mix)), "rms", np.sqrt(np.mean(mix**2)))
write(
    "build/bench.wav" if "micro" in __import__("sys").argv else "build/music.wav", sr, np.int16(31999 * mix)
)
