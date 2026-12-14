"""Construction studies used before the full head grammar."""

from motion import *


def study(detail=0):
    p = Page()
    p.tag = "construction"
    p.ellipse(70, 66, 37, 40, 0.17, 20, 397)
    p.add([68, 18, 68, 61, 72, 113], 0.14)
    p.add([23, 71, 63, 74, 119, 72], 0.16)
    p.tag = "cheek"
    p.add([34, 65, 39, 88, 52, 100, 71, 111, 94, 96, 105, 71], 0.5)
    for side in [-1, 1]:
        x = 70 + 17 * side
        p.tag = "eye"
        p.add([x - 11, 73, x - 5, 67, x + 5, 67, x + 11, 71], 0.64)
        p.ellipse(x, 74, 5, 7, 0.55)
        p.add([x - 7, 81, x + 6, 81], 0.35)
        if detail:
            p.add([x - 9, 61, x - 3, 59, x + 9, 61], 0.48)
            p.ellipse(x, 73, 2, 4, 0.56)
            p.add([x - 2, 74, x - 1, 70, x, 74, x + 1, 71, x + 2, 74], 0.6)
            p.add([x - 10, 72, x - 4, 68, x + 4, 67, x + 10, 70], 0.7)
            p.add([x + side * 16, 72, x + side * 23, 69, x + side * 21, 81, x + side * 14, 86], 0.42)
    p.tag = "mouth"
    p.add([69, 82, 68, 86, 71, 87], 0.31)
    p.add([62, 95, 70, 96, 80, 93], 0.48)
    if detail:
        p.tag = "fringe"
        p.add(
            [38, 78, 42, 60, 49, 49, 51, 63, 62, 53, 67, 41, 67, 65, 80, 51, 87, 42, 89, 56, 97, 65, 101, 79],
            0.59,
            curve=False,
        )
        p.add([35, 73, 27, 54, 30, 38, 48, 23, 75, 17, 98, 29, 113, 51, 106, 78], 0.55)
        p.tag = "collar"
        p.add([55, 103, 54, 121, 27, 132, 17, 147], 0.5)
        p.add([85, 103, 86, 121, 112, 132, 124, 148], 0.5)
        p.add([40, 126, 70, 148, 99, 128], 0.4)
    return p


if __name__ == "__main__":
    from ink import draw

    for i, name in enumerate(["touch", "lift", "wrist"]):
        draw(study(int(i > 1)), name, name, 6)
