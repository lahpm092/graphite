"""Run on the card and save complete trajectories, including moves in the air."""

from cuda_run import *
from pages import pages

results = {}
rules = json.load(open("search.json"))["steps"]
launch()
for i, (name, page, step) in enumerate(pages()):
    k, idx = page.plan()
    trajectory = batch([k], [rules[step]], record=True)[0]
    print(name, len(k), np.ptp(trajectory[:, 29:32], axis=0), flush=True)
    results[name] = trajectory
    results[name + "_keys"] = k
    if i in (3, 4, 5, 6, 9):
        time.sleep(0.45)  # brief quiet window before querying shared load
        guard()
np.savez_compressed("pages.npz", **results)
guard()
