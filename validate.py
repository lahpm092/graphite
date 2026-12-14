"""Structural, numerical and intervention checks. Run after make.sh."""

from run import *
import hashlib, json
from tendons import angles, excursions
from pathlib import Path


def validate():
    d = np.load("runs/pages.npz")
    q = np.zeros((52, 26), "f")
    for i in range(26):
        q[2 * i : 2 * i + 2, i] = [-200, 200]
    arm = bones(q, True)
    lo = np.diag(q[::2])
    hi = np.diag(q[1::2])
    assert np.all(hi > lo)
    assert np.max(abs(angles(excursions(q)) - q)) < 1e-8
    assert np.allclose(np.linalg.norm(arm[:, 0] - arm[:, 25], axis=1), 16)
    assert arm[0, 0, 0] > 31 and arm[1, 0, 0] < 0.2
    assert np.max(abs(arm[:, -3:] @ arm[:, -3:].transpose(0, 2, 1) - np.eye(3))) < 1e-6
    # For two equal-length steps the constrained wrist must not shorten phalanges.
    for i in range(5):
        lengths = np.linalg.norm(np.diff(arm[:, 1 + i * 4 : 5 + i * 4], axis=1), axis=2)
        assert np.ptp(lengths, axis=0).max() < 0.00005
    rules = json.load(open("runs/search.json"))["steps"]
    report = json.load(open("runs/pages.json"))
    keys = []
    for name, row in report.items():
        x = d[name]
        qr = x[:, :26].copy()
        bones(qr, True)
        assert np.allclose(qr, x[:, :26])
        assert np.allclose(np.linalg.norm(x[:, 32:35], axis=1), 1, atol=0.0001)
        assert np.min(x[:, 31]) > -0.0001 and np.max(abs(x[:, 31] * x[:, 35])) < 0.0001
        assert np.min(x[:, 39:42]) > 0 and np.max(x[:, 54]) < 0.85
        k = d[name + "_keys"]
        local = simulate(k, rules[row["rule"]])
        assert np.max(abs(local[:, 29:32] - x[:, 29:32])) < 0.001
        assert np.max(abs(local[:, 35] - x[:, 35])) < 0.001
        if Path("output/" + name + ".png").exists():
            assert (
                hashlib.sha256(Path("output/" + name + ".png").read_bytes()).hexdigest()
                == row["paper_sha256"]
            )
        if name in ["lab0", "lab1", "lab4", "wrist"]:
            keys.append(k)
    assert np.array_equal(keys, np.broadcast_to(keys[0], (4, *keys[0].shape)))
    names = [
        "pronation",
        "wrist flexion",
        "radial deviation",
        "radial opening",
        "palmar opening",
        "opposition roll",
        "thumb MCP",
        "thumb IP",
    ]
    for digit in ["index", "middle", "ring", "little"]:
        names += [digit + " " + s for s in ("radial spread", "MCP", "PIP", "DIP")]
    names += ["ring cup", "little cup"]
    with open("runs/angles.csv", "w") as table:
        table.write("index,name,low_deg,high_deg,grip_deg,nova_min_deg,nova_max_deg\n")
        for i, s in enumerate(names):
            a = d["nova"][:, i]
            table.write(f"{i},{s},{lo[i]:.1f},{hi[i]:.1f},{a[0]:.4f},{a.min():.4f},{a.max():.4f}\n")
    print("52 endpoints, digital lengths, rotation, grip, contact, checksums, replay and control tasks OK.")
    # Counterfactual rollouts hold all other coefficients fixed. No refit.
    variants = {
        "selected": {},
        "remove_lift": {0: 0},
        "remove_preview": {3: 0, 13: 0},
        "remove_wrist": {5: 0},
        "remove_digit_modes": {6: 0, 11: 0, 14: 0},
        "remove_contact_predictor": {7: 0, 8: 0},
        "remove_feedback": {9: 0, 10: 0},
        "remove_inverse": {12: 0},
        "remove_curvature": {13: 0},
    }
    data = {}
    for name, changes in variants.items():
        r = rules["inverse"].copy()
        for i, v in changes.items():
            r[i] = v
        data[name] = {}
        for task, k in [
            ("heldout", testset(1).plan()[0]),
            ("nova", d["nova_keys"]),
            ("squall", d["squall_keys"]),
            ("peach", d["peach_keys"]),
        ]:
            x = simulate(k, r)
            a = stats(k, x)
            a["arm_rms_speed"] = float(
                np.mean(np.sum(np.diff(x[:, 26:29], axis=0) ** 2, axis=1)) ** 0.5 * 240.0
            )
            data[name][task] = a
        print(
            name,
            *[round(data[name]["nova"][z], 5) for z in ["xy_rms_mm", "p_rms_N", "dragged", "arm_rms_speed"]],
        )
    json.dump(data, open("runs/interventions.json", "w"), indent=2)
    k = d["nova_keys"]
    for _ in range(2):
        simulate(k, rules["inverse"])
    timings = []
    for _ in range(8):
        tic = time.perf_counter()
        simulate(k, rules["inverse"])
        timings.append(time.perf_counter() - tic)
    speed = [json.loads(s) for s in open("runs/speed.jsonl")]
    throughput = [x["ticks_s"] for x in speed if x["jobs"] == 2048]
    print("Host median", len(k) / np.median(timings), "CUDA median", np.median(throughput))
    json.dump(
        dict(
            host_nova_s=timings,
            host_hz=len(k) / np.median(timings),
            cuda_search_median_hz=np.median(throughput),
            batches=len(throughput),
        ),
        open("runs/performance.json", "w"),
        indent=2,
    )


if __name__ == "__main__":
    validate()
