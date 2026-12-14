# Teaching the hand a new motion

Start with the [native setup](RUN.md). Work in a branch and keep the original recordings for comparison. The fastest experiment changes a goal or a coefficient. A new physical tool requires a different grip fit and contact model.

## 1. Find a failure with nine strokes

Run `./py experiment.py`. Open the three PNG files in `build/`. The [example](experiment.py) draws a planet, part of a ring, a moon and three stars. It plans the strokes once. Each trial starts from a fresh hand state.

| Program | XY RMS on requested contact | Fraction of planned air samples with contact |
|---|---:|---:|
| First arm controller | 2.3455 mm | 100% |
| Selected controller with lift gain zeroed | 0.0112 mm | 76.95% |
| Selected controller | 0.0112 mm | 0% |

The two bottom rows have nearly identical position accuracy. One leaves lines between stars. This is why the example checks pressure and stray marks separately. These are reference measurements from macOS using the original GPU-selected coefficients. The reporting mask counts an air sample above 0.18 mm and a stray load above 0.035 N.

## 2. Change the goal

Replace the body of `motif()` in the example with a new task. This one tests changes in curvature and pressure as a row of connected loops gets tighter.

```python
    page = Page()
    page.tag = "loops"
    for row, radius in enumerate([9, 6, 3]):
        t = np.linspace(0, 8 * np.pi, 129)
        x = 28 + 3.2 * t + radius * np.sin(t)
        y = 50 + 30 * row + radius * np.cos(t)
        page.add(np.column_stack((x, y)), f=0.32 + row * 0.12, tempo=0.85)
    return page
```

- Use millimetres. The sheet is 140 × 164 with its origin at the upper left. Set a tag other than `drills` to use the portrait orientation. Keep goals inside the sheet.
- Each `Page.add` creates a distinct stroke, with lift scheduled before the stroke. Pass a single path to maintain continuous contact. Use `curve=False` for straight segments. `f` sets the force scale in newtons, `tempo` scales speed, and `taper` shapes the light ends.
- [motion.py](motion.py) samples goals every 1/240 s. `keys` is an N × 4 array of desk x, desk y, target load and lift. `simulate` pads both ends for three samples of preview. `frames` is N × 56. [Read the column map](RUN.md#frame-format) before changing the output.
- The renderer consumes `Paper(frames)`. Preserve this separation so contact failures stay visible. The example overwrites only its previous outputs in `build/`.

For a quick hand-drawn input, use **Draw your own** in the [browser](https://lahpm092.github.io/graphite/). The exported motion CSV describes the simulation. It is different from the four-channel goal array.

## 3. Test a motion rule

Start with `programs["inverse"].copy()` in the example. Set one coefficient to zero and compare against the unmodified controller on the same keys. [solver.h](solver.h) defines the exact order of the float array.

| Index | Meaning | Useful comparison |
|---|---|---|
| 0–2 | Lift, depth, vertical offset | Unwanted connecting lines and lost contact |
| 3 | Velocity lead | Lag on long strokes |
| 4 | Route, 0 for arm, 1 adds wrist, 2 adds tripod steering | Effort distribution. Set pinch to zero as well to disable independent squeeze. |
| 5–6 | Wrist and digit gains | Base speed and joint excursions |
| 7–8 | Elastic and drag prediction | Pressure-dependent sideways drift |
| 9–10 | XY and load feedback | Overshoot and correction after turns |
| 11 | Pinch | Pad compression and shear demand |
| 12–13 | Inverse response and curvature preview | Tight corners and changes in speed |
| 14 | Digital share of lift | Base travel versus finger motion |

Try zeroing indices 3 and 13 together. Inspect the contour around a sharp turn. Then change only 5 and measure RMS speed of the base. [validate.py](validate.py) contains nine matched interventions. A small tracking change can conceal a big change in joint use.

## 4. Search for a better rule

1. Add representative calibration gestures to [motion.py](motion.py). Change `drills()` in [search.py](search.py) to generate variants. The batch expects equal-length tapes. Geometric rotation and scaling preserve length in samples. Keep a different pattern for evaluation.
2. Decide which failure matters. The eight [score accumulators](kernel.cu) are summed squared point error, summed squared load error, misses, stray contacts, maximum friction demand, worst negative clearance, summed squared base displacement per tick and requested contact count. The search mask thresholds differ slightly from [reporting](run.py). Inspect both when changing the objective.
3. Change `loss()` to weight the relevant failure. For example, increase the stray term from 4 to 8 to prioritize clean lifts. Keep the original held-out drill and the new task out of selection. Save the baseline before rerunning, since the next search replaces `build/search/`.
4. Run `./py search.py --cpu` and then `./py experiment.py build/search/search.json`. The CUDA alternative is in the [run guide](RUN.md). Compare at fixed goals, including speed, load, miss rate, drag, compression and clearance. Report regressions alongside gains.
5. For a new operator, first replace an existing term while preserving its array slot. If adding a slot, update Rule, search bounds and mutation lists, CPU and CUDA checks, the smoke program, Python bindings, stored programs, browser control buffers and test data. Check the byte size of State against the 256-byte per-job allocation in [cuda_run.py](cuda_run.py). Rebuild native and browser binaries.

After a deliberate change to the physics, agreement with old reference frames can fail as expected. Freeze a new version of the grip, policy, inputs and outputs together. Keep the old paper hashes and scores attached to the original experiment.

## 5. Go beyond pencil strokes

**Try a different pose.** `model.bones(q, project=True)` maps rows of 26 angles in degrees to 34 three-vectors. The first 26 are landmarks, followed by five nail vectors and three hand axes. Projection can modify the supplied float32 angle buffer. Pass a copy when preserving the requested angles. Interpolate a wave or finger tap in angle space and check the wrist frame and fingertip positions. This is kinematics. A tap against a surface needs a fingertip contact model.

**Isolate the fingers.** Start from [micro.py](micro.py) and the `isolated` entry point in [bridge.cpp](bridge.cpp). They hold the base and wrist still and drive three coordinated finger modes. Replace the five-stroke eye with a new small target while retaining a held-out calibration signal. Check the force response and drift before enlarging the workspace.

**Change tools.** For a stylus of another diameter, update the barrel geometry in [fit.py](fit.py), the contact model in [contact.py](contact.py), and matching contact and display geometry in [solver.h](solver.h), [surface.cpp](surface.cpp) and [render.cpp](render.cpp). Refit with `./py fit.py`, `./py contact.py` and `./make.sh`. Recheck that all pads stay loaded, the shear-to-normal ratio stays below the assumed 0.85 sticking limit and the little finger clears the desk. Rebuild the mesh and viewer. A paintbrush needs bristle mechanics and a different deposition rule. Grasp acquisition, slip and release need new state transitions and moving contacts.

See [MODEL.md](MODEL.md) for units, assumptions, anatomy references and the distinction between visible skin and mechanical feedback.
