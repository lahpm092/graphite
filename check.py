from run import *
import json


def verify():
    data = np.load("runs/heldout.npz")
    k = data["keys"]
    rules = json.load(open("runs/search.json"))["steps"]
    report = {}
    for (name, r), out in zip(rules.items(), data["frames"]):
        here = simulate(k, r)
        q = stats(k, out)
        q.update(
            max_cpu_gpu_tip_diff=float(abs(here[:, 29:32] - out[:, 29:32]).max()),
            max_cpu_gpu_force_diff=float(abs(here[:, 35] - out[:, 35]).max()),
        )
        report[name] = q
        print(name, {k: round(v, 5) for k, v in q.items()})
    json.dump(report, open("runs/check.json", "w"), indent=2)


if __name__ == "__main__":
    verify()
