from skin import *
import json


def check():
    prepare()
    z = np.load("runs/pages.npz")
    result = {}
    for name in ["touch", "lift", "wrist", "contour", "nova", "squall", "peach"]:
        f = z[name]
        idx = np.unique(
            np.r_[np.linspace(0, len(f) - 1, 65).astype(int), f[:, 35:].argmin(0), f[:, 35:].argmax(0)]
        )
        take = np.ascontiguousarray(f[idx])
        out = np.empty((len(idx), 5), "f")
        lib.surface_checks(addr(take), len(take), addr(out))
        print(name, len(idx), out.min(0), out.max(0))
        result[name] = {"samples": len(idx), "min": out.min(0).tolist(), "max": out.max(0).tolist()}
        assert out[:, 4].min() >= 0 and np.max(abs(out[:, :4] - 3.73)) < 0.14
    json.dump(result, open("runs/surface.json", "w"), indent=2)


if __name__ == "__main__":
    check()
