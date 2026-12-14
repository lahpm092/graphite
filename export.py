from ink import *
from pages import pages
import hashlib


def export():
    d = np.load("runs/pages.npz")
    rules = json.load(open("runs/search.json"))["steps"]
    report = {}
    for name, page, step in pages():
        out = d[name]
        k = d[name + "_keys"]
        local = simulate(k, rules[step])
        assert np.allclose(k, page.plan()[0], atol=2e-4)
        s = stats(k, out)
        err = abs(local - out)
        s.update(
            seconds=len(out) / 240,
            strokes=len(page.paths),
            rule=step,
            tip_err_mm=float(err[:, 29:32].max()),
            force_err_N=float(err[:, 35].max()),
        )
        print(name, round(s["max_mu"], 3), round(s["tip_err_mm"], 6), round(s["force_err_N"], 6))
        assert s["tip_err_mm"] < 0.001 and s["force_err_N"] < 0.001
        assert s["min_clearance_mm"] > 0 and s["min_pad_load_N"] > 0 and s["max_mu"] < 0.85
        assert np.isfinite(out).all()
        assert np.min(out[:, 31]) > -0.0001 and np.max(abs(out[:, 31] * out[:, 35])) < 0.0001
        path = "output/" + name + ".png"
        Paper(out, 12 if step == "inverse" and not name.startswith("lab") else 8).image().save(path)
        s["paper_sha256"] = hashlib.sha256(open(path, "rb").read()).hexdigest()
        report[name] = s
    json.dump(report, open("runs/pages.json", "w"), indent=2)


if __name__ == "__main__":
    export()
