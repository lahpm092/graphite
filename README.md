# Graphite · A hand learns to draw

**[Try the live simulator](https://lahpm092.github.io/graphite/) · [Watch the 96-second film](https://github.com/lahpm092/graphite/releases/download/v1.0.0/Graphite.mp4) · [Download the offline lab](https://github.com/lahpm092/graphite/releases/download/v1.0.0/Graphite.html) · [Get the complete archive](https://github.com/lahpm092/graphite/releases/download/v1.0.0/Graphite.zip)**

What happens if you give a simulated hand a pencil and tell it where you want the strokes to go? The first hand drew a line straight through both eyes on its way to the next stroke. It had never learned to lift the pencil.

[![Interactive lab showing the simulated right hand drawing Nova, with pressure and pad compression readouts](output/Lab.png)](https://lahpm092.github.io/graphite/)

Graphite simulates a 26-angle right hand, forearm, four soft contacts and a pencil at **240 steps per simulated second**. The same mechanical step runs in native C++, CUDA and browser WebAssembly. Only the solved pencil tip and contact load can leave graphite on the page.

The portraits come from **authored stroke plans**. A program search selected movement rules and tuned their coefficients on practice strokes. The search had no access to the portraits or their scores. No neural network was trained. The reel follows the progression from the first marks through three original characters.

![Nova, Squall and Peach, all drawn from simulated pencil contact](output/Portraits.jpg)

| If you want to… | Start here |
|---|---|
| Play, inspect a grip or submit a sketch | [Live lab](https://lahpm092.github.io/graphite/) or [one offline HTML file](https://github.com/lahpm092/graphite/releases/download/v1.0.0/Graphite.html) |
| Run a native simulation and repeat the search on CPU or GPU | [Installation and tests](RUN.md) |
| Add a gesture, change the grip or optimize movement | [Hands-on guide](EXTENDING.md) and [nine-stroke example](experiment.py) |
| Audit the biomechanics, equations, assumptions and source literature | [Model notes](MODEL.md) and [joint table](runs/angles.csv) |
| Inspect every recorded frame or the separate finger study | [Trace format](RUN.md#frame-format) and [finger-only film](https://github.com/lahpm092/graphite/releases/download/v1.0.0/Only_fingers.mp4) |

## How the experiment worked

1. **Reduce the anatomy.** Represent forearm roll, wrist flexion and deviation, thumb opposition, finger joints and palm cupping as 26 angles. Use a translating base for shoulder and elbow reach. Check segment lengths, joint bounds and tendon excursion estimates across the range.
2. **Fit the grip.** Seat a 7.4 mm pencil between thumb, index and middle fingers, supported by the first web. Fit the pose with constrained least squares. Precompute the small matrices that map pad displacement to tool motion.
3. **Separate motion from appearance.** The mechanical solver carries three memory values for each soft patch. It computes bending of the grip, paper reaction and sliding drag. A separate mesh follows the bones and contact deformation for display. This keeps the full skin mesh out of the controller search.
4. **Write a language for marks.** Plan splines, arcs, hatching, pauses, pressure changes and lifts. Convert them to a sequence of requested positions, loads and heights. A bad controller can miss those requests.
5. **Search explicit motion rules.** Start with the arm alone. Unlock lift, wrist steering, finger coordination and predictive compensation in stages. Evaluate 25 populations of 512 plus the baseline on four variants of a drill. Keep 16 candidates per generation. Penalize errant contact, tracking error, excessive grip demands and base motion. [Inspect the winning programs](runs/search.json).
6. **Test unseen motion.** Reserve a second drill. Compare joint limits, lost contact, stray marks, pressure and tracking. Replay the same 27 strokes through different controllers to isolate motor changes from changes in the drawing plan.
7. **Review the paper.** A separate AI reviewer judged images alone. Its comments prompted edits to hair and accessory strokes. The final run also corrected the page orientation. Original and revised traces are included.
8. **Check what the fingers contribute.** Removing finger adjustments barely changed full-page tracking because the arm could compensate. So a second experiment froze the arm and wrist. It selected 18 terms from 549 candidate features and drew a miniature eye using only three finger commands.

## Try it

Open the [live lab](https://lahpm092.github.io/graphite/) or download `Graphite.html` and open the saved file in a recent browser. The offline version has the data and WebAssembly inside. No service, account, GPU workstation or installation is needed.

- **Drawing lab** opens partway through Nova. Select **Start**, then **Play** to see the whole drawing. Scrub, rotate by dragging, zoom by scrolling, or follow the point with **Tip view**. Switch between skin, compression, skeleton and paper. The coral overlay shows the affected regions. The panel reports actual simulated indentation in mm.
- For a controlled comparison, choose **03 · Wrist** and switch the motor program between **01 · Arm only**, **02 · Lift between strokes**, and **05 · Full control**. The planned marks remain identical. The review only applies to the matched original program.
- **Joint explorer** has 26 sliders across seven joint groups. Try turning the palm up, then open and curl the hand. Changes here are independent of the calibrated grasp. The angles and digital tendon excursions appear beside the model.
- **Draw your own** lets you supply a sketch. Press **Run through hand** to convert your strokes into motion requests and replay the simulated pencil. **Save motion CSV** exports the calculated trajectory. Drafts live in the current tab only.

## Independent review

One independent AI review agent inspected just the seven paper PNGs, without seeing the code or controller metrics. Its benchmark was a decent first manga drawing by a junior high school beginner at 5/10 and accomplished professional work at 10/10. These are subjective image ratings. The first review prompted changes to overlapping hair and accessory strokes. The agent then inspected the revised images from the corrected right-hand page angle. [Scores and comments](review.json) include both rounds.

| Reviewed paper | Score | Planned strokes | What changed |
|---|---:|---:|---|
| [Touch](output/touch.png) | 2 | 12 | A loaded point dragged between facial features. |
| [Lift](output/lift.png) | 3.5 | 12 | Raising the hand removed those lines. |
| [Wrist](output/wrist.png) | **5** | 27 | Motion preview, wrist steering and a new plan with shoulders, pupils and hair. |
| [Contour](output/contour.png) | 5.5 | 91 | Digital control, a tilted head and a more detailed silhouette. |
| [Nova](output/nova.png) | **7.5** | 381 | Star clip, catchlights, cross strokes and sailor collar. |
| [Squall](output/squall.png) | **7** | 380 | Narrowed eyes, storm hair and a high collar. |
| [Peach](output/peach.png) | **7.5** | 289 | A wink, twin tails and a wide smile. |

The wrist drawing met the requested bar first. The later portraits add detail, including some remaining overlaps in the hair and hatching. The reel arranges recorded versions by capability. It is an edited reconstruction of development with accelerated playback, a range demonstration and real-time inserts.

## What the machine discovered

The project uses original reusable eye, jaw, hair, garment and hatching primitives. They issue stroke goals. A separate search selected which control operations to combine and tuned their coefficients on practice patterns, without seeing any portrait or human drawing score. There was no image tracing or direct drawing of desired paths onto the finished papers. Only the solved point trajectory under pressure enters the graphite renderer. The controller knows upcoming goals, so the millimetre errors measure tracking inside this particular simulation. They are not evidence of human-level motor accuracy, biological validation or independent artistic invention.

| Test | Result |
|---|---|
| Same 27-stroke plan with [arm only](output/lab0.png), [lift](output/lab1.png), [full controller](output/lab4.png) | 2.525, 2.565, 0.016 mm tip RMS respectively. Lift solved stray lines before it solved tracking. |
| Held-out drill | 2.423 mm tip RMS at baseline, 0.014 mm with the selected controller. Final load RMS error 0.019 N. |
| Three finished portraits | 114,873 simulation steps, 1,050 strokes and 478.6 simulated seconds. Tip error 0.015–0.017 mm RMS per portrait. Between 0.37% and 0.46% of requested contact samples fell under the mark threshold. |
| [Miniature eye](output/micro.png) | With the base, forearm rotation and wrist fixed, three digit modes traced a 3.3 mm eye at 0.0072 mm RMS. A simple uncorrected inverse gave 0.101 mm. |
| Cross-check | The desktop and browser solvers reproduced the GPU runs within 0.00007 mm per tip coordinate. This checks implementation agreement. |

The arm supplies most of the page-scale motion. On Nova, omitting wrist steering reduced position error slightly but raised arm RMS speed from 90.5 to 96.3 mm/s. Removing the finger adjustments alone changed RMS by less than 0.001 mm. This motivated the separate locked-base experiment. See [counterfactuals](runs/interventions.json), [finger-only regression](runs/micro.json) and [anatomy](MODEL.md).

## Scope and license

The hand begins with the pencil seated. The grip model is a local approximation. It cannot pick up the tool, change grasps, simulate gross slip or predict muscle activation. The range limits combine literature and engineering assumptions. The results are simulation measurements and subjective image reviews. No clinical validation or human performance study was conducted.

Built with OpenAI Codex. The [MIT license](LICENSE) covers this entire project, including the source, bundled data, artwork, original music and films. Third-party dependencies and external references retain their own terms.
