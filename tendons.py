"""Digital tendon coordinates, with a reversible intrinsic shape coordinate.
Constant joint moment arms in mm, Franko et al. 2011, table 1 (PMC3124620).
The digital part of each excursion excludes the wrist and thumb CMC.
"""

import numpy as np

FDS = np.array([[16.78, 9.07, 0], [13.28, 8.69, 0], [16.52, 8.48, 0], [12.45, 6.77, 0]])
FDP = np.array([[15.48, 10.71, 7.71], [13.06, 11.81, 7.77], [15.13, 9.49, 7], [12.91, 8.61, 8.69]])
FPL = np.array([16.63, 11.74])


def matrix():
    a = np.eye(26)
    a[6:8, 6:8] = np.array([FPL, [1, -1]]) * np.pi / 180
    for i in range(4):
        j = 9 + 4 * i
        a[j : j + 3, j : j + 3] = np.array([FDS[i], FDP[i], [1, -1, -1]]) * np.pi / 180
    return a


basis = matrix()
inverse = np.linalg.inv(basis)


def excursions(q):
    return np.asarray(q) @ basis.T


def angles(a):
    return np.asarray(a) @ inverse.T


def drives():
    from pathlib import Path

    m = np.load("build/matrices.npz" if Path("build/matrices.npz").exists() else "runs/matrices.npz")
    q = np.zeros((26, 4))
    q[3:16, :3] = m["fingers"]
    q[3:16, 3] = m["squeeze"]
    return basis @ q


if __name__ == "__main__":
    import json

    d = np.load("runs/pages.npz")
    result = {}
    for key in ("wrist", "contour", "nova", "squall", "peach"):
        q = d[key][:, :26]
        excursion = excursions(q)
        assert np.max(abs(angles(excursion) - q)) < 1e-9
        result[key] = dict(
            zip(
                (
                    "thumb_FPL",
                    "index_FDS",
                    "index_FDP",
                    "middle_FDS",
                    "middle_FDP",
                    "ring_FDS",
                    "ring_FDP",
                    "little_FDS",
                    "little_FDP",
                ),
                np.ptp(excursion[:, [6, 9, 10, 13, 14, 17, 18, 21, 22]], axis=0),
            )
        )
    np.savetxt(
        "runs/drives.csv", drives(), header="local_x,local_y,local_z,squeeze", comments="", delimiter=","
    )
    print(result["nova"])
    json.dump(result, open("runs/tendons.json", "w"), indent=2)
