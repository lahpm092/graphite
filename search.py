"""Grammar-guided numeric program regression. Search only on drills, never the portraits."""

import sys
from pathlib import Path

if "--cpu" in sys.argv:
    from cpu_run import launch, guard, batch
    destination = Path("build/search")
else:
    from cuda_run import launch, guard, batch
    destination = Path(".")
from motion import *
import json

names = "lift depth bias lead route wrist fingers compliance friction xy_feedback load_feedback pinch inverse curvature digital_lift".split()
low = np.array([0.18, 0.55, -0.05, 1, 0, 0.32, 0.12, 0.3, 0.0, 0.0, 0.0, -0.05, 1.0, 0.0, 0.14])
high = np.array([1.22, 1.67, 0.15, 7.5, 2, 1.08, 0.67, 1.75, 1.6, 1.1, 0.55, 0.21, 6.3, 7.2, 0.52])
init = np.array([0, 0.45, 0.12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0])


def grammar(rule):
    parts = ["reach"]
    for i, op in enumerate(names):
        if rule[i] == 0:
            continue
        if i == 4:
            parts.append(["arm", "arm+wrist", "arm+wrist+tripod"][int(rule[i])])
        else:
            parts.append("%s(%.5g)" % (op, rule[i]))
    return " -> ".join(parts)


def drills():
    a = testset().plan()[0]
    all = []
    for deg, scale in [(0, 1), (70, 0.72), (-47, 1.05), (180, 0.81)]:
        t = deg * pi / 180
        b = a.copy()
        b[:, :2] = b[:, :2] @ np.array([[cos(t), sin(t)], [-sin(t), cos(t)]]) * scale
        all.append(b)
    return np.array(all)


def loss(s):
    n = s[:, :, 7]
    xy = (s[:, :, 0] / n) ** 0.5
    force = (s[:, :, 1] / n) ** 0.5
    lost = s[:, :, 2] / n
    stray = s[:, :, 3] / n
    arm = (s[:, :, 6] / n) ** 0.5
    return (
        (xy + 2.4 * force + 1.8 * lost + 4 * stray + 0.09 * arm).mean(1)
        + np.maximum(0, s[:, :, 4].max(1) - 0.72) * 3
        - np.minimum(0, s[:, :, 5].min(1)) * 3
    )


def search():
    destination.mkdir(exist_ok=True, parents=True)
    tapes = drills()
    rng = np.random.default_rng(8319)
    records = []

    def evolve(label, parents, active, route, iterations):
        elite = parents.copy()
        for t in range(iterations):
            rules = elite[rng.integers(0, len(elite), 512)]
            if t == 0:
                rules[:, 4] = route
                for i in active:
                    if np.all(rules[:, i] == 0) or i in [1, 2]:
                        rules[:, i] = rng.uniform(low[i], high[i], len(rules))
            for i in active:
                # Delete, insert, swap coefficient or locally perturb an operator.
                r = rng.random(len(rules))
                col = rules[:, i]
                mag = (high[i] - low[i]) * (0.155 * (0.79**t) + 0.01)
                col[:] = np.clip(col + rng.normal(0, mag, len(col)) * (r < 0.76), low[i], high[i])
                col[r > 0.93] = rng.uniform(low[i], high[i], np.sum(r > 0.93))
                if i in (7, 8, 9, 10, 11, 12, 13):
                    col[(r > 0.76) & (r <= 0.86)] = 0.0
            if t > 0:
                rules[: len(elite)] = elite
            scores = batch(tapes, rules)
            L = loss(scores)
            ids = np.argsort(L)[:16]
            elite = rules[ids]
            append(label, elite[0], scores[ids[0]], L[ids[0]], 512)
            if t % 4 == 3:
                guard()
        return elite

    def append(label, r, s, l, count):
        records.append(
            dict(
                stage=label,
                loss=float(l),
                rule=r.tolist(),
                program=grammar(r),
                summary=s.tolist(),
                tested=count,
            )
        )
        print(label, round(float(l), 4))

    b = batch(tapes, [init])
    append("touch", init, b[0], loss(b)[0], 1)
    first = evolve("lift", init[None], [0, 1, 2], 0, 3)
    second = evolve("wrist", first, [0, 1, 2, 3, 5, 7, 8, 9], 1, 5)
    third = evolve("tripod", second, [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 14], 2, 5)
    final = evolve("inverse", third, [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14], 2, 12)
    steps = {row["stage"]: row["rule"] for row in records}
    test = testset(1).plan()[0]
    out = batch([test], list(steps.values()), True)
    np.savez_compressed(destination / "heldout.npz", keys=test, frames=out)
    json.dump(dict(log=records, steps=steps), open(destination / "search.json", "w"), indent=1)
    print(grammar(final[0]))


if __name__ == "__main__":
    launch()
    search()
    guard()
