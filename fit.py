"""Constrained fit of a static tripod, then local finger synergies around it."""

from model import *
from scipy.optimize import least_squares

np.set_printoptions(suppress=True, precision=3)
start = np.array(
    [
        54,
        -19,
        5,
        38,
        41,
        80,
        35,
        23,
        4,
        41,
        65,
        12,
        5,
        55,
        73,
        31,
        3,
        57,
        82,
        41,
        2,
        55,
        78,
        46,
        5,
        11,
        0,
        0,
        33,
        -19,
        119,
        -0.35,
        -0.77,
        32,
        31,
        26,
        184,
        64,
        -56.0,
    ],
    float,
)
scale = np.array(
    [
        12,
        10,
        8,
        18,
        17,
        24,
        19,
        16,
        8,
        14,
        15,
        17,
        8,
        14,
        16,
        16,
        7,
        14,
        14,
        16,
        9,
        14,
        12,
        12,
        4,
        6,
        1,
        1,
        8,
        24,
        22,
        0.27,
        0.26,
        4,
        4,
        4,
        8,
        7,
        7,
    ]
)
lo = np.array(
    [
        35,
        -35,
        -16,
        -15,
        -10,
        18,
        0,
        -10,
        -12,
        10,
        12,
        -4,
        -9,
        18,
        20,
        0,
        -9,
        25,
        25,
        5,
        -12,
        20,
        35,
        7,
        0,
        0,
        -1,
        -1,
        22,
        -75,
        80,
        -1.3,
        -1.2,
        24,
        24,
        18,
        144,
        30,
        -95,
    ]
)
hi = np.array(
    [
        76,
        -3,
        15,
        60,
        58,
        110,
        57,
        84,
        11,
        80,
        93,
        60,
        8,
        82,
        93,
        62,
        9,
        80,
        94,
        70,
        11,
        80,
        89,
        72,
        10,
        19,
        1,
        1,
        40,
        2,
        180,
        0.4,
        -0.24,
        52,
        47,
        42,
        218,
        95,
        -28,
    ]
)
R = np.array([0, 14, 12, 10, 9.6, 10, 9, 7.9, 7.25, 10, 9.15, 8, 7.5, 10, 8.8, 7.8, 7.3, 9.1, 7.8, 6.8, 6.4])
ids = np.array([1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15, 17, 18, 19])
ai = np.repeat(ids, 5)
al = np.tile(np.arange(5) * 0.25, 15)[:, None]
rad = (1 - al[:, 0]) * R[ai] + al[:, 0] * R[ai + 1]
i, j = np.where(
    ((ai[:, None] - 1) // 4 == (ai[None, :] - 1) // 4 + 1)
    | ((ai[:, None] >= 9) & (ai[:, None] < 12) & (ai[None, :] < 4))
)
pads = np.array([4, 8, 12])


def targets(x, tip, u, d=1.35):
    phi = np.deg2rad(x[-3:])
    a, b, _ = basis(u)
    N = np.outer(np.cos(phi), a) + np.outer(np.sin(phi), b)
    return tip + np.outer(x[33:36], u) + N * (R[pads, None] + 3.7 - d), N


def err(x):
    p, n, tip, u = grip(x)
    tgt, N = targets(x, tip, u)
    dots = (n[:3] * N).sum(1)
    s = p[ai] * (1 - al) + p[ai + 1] * al
    dist = np.linalg.norm
    shaft = dist(np.cross(s - tip, u), axis=1) - rad - 3.7
    # the last 8 mm of each pinch contact is compliant
    away = np.arange(len(s)) % 15 < 13
    r = [
        (x - start) / scale,
        (p[pads] - tgt).flatten() * 18,
        np.minimum(0, dots - [0.6, 0.45, -0.22]) * 7,
        np.minimum(0, shaft[away] - 0.12) * 2,
        np.minimum(0, shaft + 1.5) * 3,
        np.minimum(0, s[:, 2] - rad - 1.7) * 3,
        np.minimum(0, dist(s[i] - s[j], axis=1) - 0.97 * (rad[i] + rad[j])) * 1.6,
        np.array([(p[19, 2] - 9) * 0.38, (p[20, 2] - 9) * 0.3]),
        np.minimum(0, dist(np.cross(p[[1, 5, 21]] - tip, u), axis=1) - [21, 17, 18]),
        np.maximum(
            0, np.abs(x[[8, 12, 16, 20]]) - [21, 15, 17, 20] * (1 - 0.76 * x[[9, 13, 17, 21]] / 85) + 1.6
        )
        * 2,
    ]
    return np.concatenate(r)


def jac(f, x):
    h = 0.002
    return np.array([(f(x + dx) - f(x - dx)) / (2 * h) for dx in np.eye(len(x)) * h]).T


def base():
    fit = least_squares(
        err, start, jac=lambda x: jac(err, x), x_scale=scale, bounds=(lo, hi), ftol=1e-6, max_nfev=130
    )
    x = fit.x
    x[26:28] = 0
    print("loss", fit.cost, fit.nfev, x)
    p, n, tip, u = grip(x)
    t, N = targets(x, tip, u)
    print(p, "\n", tip, u, "\n", n, "\n", N, "\n", t - p[pads], (n[:3] * N).sum(1))
    s = p[ai] * (1 - al) + p[ai + 1] * al
    print("shaft gaps", (np.linalg.norm(np.cross(s - tip, u), axis=1) - rad - 3.7).reshape(5, -1))
    return x


if __name__ == "__main__":
    x = base()
    np.save("build/grip.npy", x)
