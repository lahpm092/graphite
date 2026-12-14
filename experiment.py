"""A pen-lift experiment. Use ./py experiment.py [path/to/search.json]."""
from pathlib import Path
import json
import sys

import numpy as np

from ink import Paper
from motion import Page
from run import simulate, stats


def motif():
    page = Page()
    page.tag = "orbit"  # Use portrait orientation, not the rotated calibration frame.
    page.ellipse(70, 82, 20, 20, f=0.55)
    page.ellipse(70, 82, 39, 7, start=155, end=385, tilt=-22, f=0.44)
    page.ellipse(102, 58, 3, 3, f=0.32)
    for x, y in [(41, 59), (93, 108), (58, 116)]:
        page.add([x - 3, y, x + 3, y], f=0.33)
        page.add([x, y - 4, x, y + 4], f=0.39)
    return page


def compare(programs):
    keys, strokes = motif().plan()
    print(len(strokes), "strokes,", len(keys), "ticks")
    selected = programs["inverse"]
    no_lift = selected.copy()
    no_lift[0] = 0
    for name, rule in [("touch", programs["touch"]), ("no_lift", no_lift), ("full", selected)]:
        frames = simulate(keys, rule)
        report = stats(keys, frames)
        speed = np.linalg.norm(np.diff(frames[:, 26:29], axis=0), axis=1) * 240
        print(name, "XY RMS %.4f mm, load RMS %.4f N, dragged %.2f%%, base RMS %.1f mm/s" % (
            report["xy_rms_mm"], report["p_rms_N"], 100 * report["dragged"], np.mean(speed**2)**0.5))
        assert np.isfinite(frames).all()
        if report["max_mu"] >= 0.85 or min(report["min_pad_load_N"], report["min_clearance_mm"]) <= 0:
            print("Warning: outside the calibrated sticking or clearance regime")
        Paper(frames, ppm=7).image().save(f"build/orbit_{name}.png")
        np.savez_compressed(f"build/orbit_{name}.npz", keys=keys, frames=frames)


if __name__ == "__main__":
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/search.json")
    compare(json.loads(source.read_text())["steps"])
