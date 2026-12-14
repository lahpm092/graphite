# A compact drawing hand

## Representation

The skeleton has 26 scalar angles in degrees, plus a prescribed translating base representing the shoulder and elbow. Positive Y points toward the fingers, positive X toward the little finger, positive Z away from the desk at full pronation. The sheet has its own rightward and downward axes. Lengths are millimetres, times seconds, forces newtons. The drawing area is 140 × 164 mm. [All limits, the initial grip and the observed Nova ranges](runs/angles.csv) are machine readable.

This model supports the main motions over representative active ranges. Individual human endpoints vary. Several values are cohort means, others are modeled working limits. The joint explorer tests single axes and a few synergies. Anatomical feasibility of arbitrary simultaneous extremes is not guaranteed. The skin fit and contact dynamics are specific to a right-handed tripod near its fitted pose.

| Index | Coordinate | Negative end | Positive end | Rationale |
|---|---|---:|---:|---|
| 0 | Forearm rotation | 90° supination | 85° pronation | Forearm rotates around a reduced radial-head to distal-ulna axis. |
| 1 | Wrist flexion | 70° extension | 80° flexion | Flexion and extension combine carpal rows. |
| 2 | Wrist deviation | 35° ulnar | 20° radial | The radial excursion is shorter. |
| 3 | Thumb radial opening | 20° across | 63° open | Model fan coordinate, referenced to the hand. |
| 4 | Thumb palmar opening | 15° back | 61° open | Model elevation coordinate. |
| 5 | Thumb opposition roll | 0° | 115° | Local frame orientation including the anatomical offset. This is not an isolated measured CMC rotation. |
| 6, 7 | Thumb MCP and IP | 8.1°, 12° extension | 60°, 88° flexion | Mean endpoints from the thumb cohort. |
| 24, 25 | Ring and little finger cupping | 3°, 5° back | 12°, 25° | Effective arch motion with axial turn equal to 0.48 times cup angle. |

The wrist and forearm bounds are rounded engineering choices in the ranges surveyed by the [FAA anthropometry handbook, exhibit 14.3.3.2.1](https://hf.tc.faa.gov/hfds/download-hfds/hfds_pdfs/Ch14_Anthropometry_and_biomechanics_Oct2009.pdf#page=33). The rotation construction follows [Cunningham's practical anatomy](https://accessmedicine.mhmedical.com/content.aspx?bookid=3473&sectionid=286275178). The ulna pivot is 16 mm from the wrist center. The radius crosses the ulna in pronation in the schematic. The elbow drawing shows two bowed links and a fixed proximal axis. Carpal bones are lumped into the wrist frame.

The [thumb measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC3653006/) distinguish radial opening, anteposition, retroposition and a functional opposition score. A measured distance or opposition grade does not uniquely determine a rotation. The negative end of each thumb opening axis and the entire roll coordinate are fits. Opposition does involve axial rotation, as [three-dimensional CT measurements](https://pubmed.ncbi.nlm.nih.gov/28888568/) show. The [fifth CMC anatomy study](https://pubmed.ncbi.nlm.nih.gov/8330771/) distinguishes flexion and rotation. [Metacarpal arch measurements](https://pubmed.ncbi.nlm.nih.gov/35256831/) support an effective arch movement of roughly 25°. The two ulnar cup coordinates are modeling choices. Index and middle basal joints are rigid.

### Four fingers

In each row the four coordinates are MCP spread, MCP flexion, PIP flexion and DIP flexion. MCP is the large knuckle, PIP the middle hinge, DIP the hinge nearest the nail. Spread is positive toward the thumb, so its anatomical action depends on which finger moves. Negative flexion is hyperextension.

| Finger | Indices | Spread | MCP | PIP | DIP |
|---|---|---:|---:|---:|---:|
| Index | 8–11 | −22 to 25 | −25.7 to 86.0 | −13.7 to 97.2 | −6.0 to 81.6 |
| Middle | 12–15 | −15 to 15 | −24.7 to 86.6 | −15.6 to 96.2 | −8.4 to 84.5 |
| Ring | 16–19 | −17 to 17 | −22.3 to 84.2 | −16.2 to 96.0 | −8.1 to 82.1 |
| Little | 20–23 | −30 to 20 | −26.3 to 85.0 | −13.2 to 91.8 | −6.8 to 84.6 |

The hinge bounds reproduce the national means in the [active range study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11436331/). Spread angles and the exact clamp are assumptions. The model narrows the spread interval by multiplying each endpoint by `1 − 0.76 clamp(MCP flexion / 85, 0, 1)`. This approximates soft-tissue restraint during flexion. Compare the [collateral ligament study](https://pubmed.ncbi.nlm.nih.gov/3610409/).

The palm places the index through little knuckles 88, 92, 88 and 78 mm distal to the wrist in the flat frame. Finger chain lengths to **pad centers**, in mm, are 42/24/13, 46/28/14, 43/26/13 and 34/19/11. The thumb uses 43/31/16 from its saddle. These are synthetic adult-scale proportions. The [forward model](anatomy.h) composes rotation matrices and constant lengths. An explorer sweep verifies all 52 endpoints and invariant segment lengths.

### Muscles and digital tendon travel

| Anatomy | Reduced action |
|---|---|
| Pronator teres and quadratus, supinator and biceps | Opposed rotation about the long forearm axis. |
| Flexor carpi radialis and ulnaris, radial and ulnar wrist extensors | Wrist flexion or extension, with the radial and ulnar components combining for deviation. |
| Flexor digitorum superficialis (FDS) | Crosses MCP and PIP and inserts on the middle phalanx. |
| Flexor digitorum profundus (FDP) | Also crosses DIP to reach the distal phalanx. |
| Extensor digitorum, lumbricals and interossei | Extension through the hood, intrinsic MCP flexion and IP extension, plus interosseous spread and closing. |
| Thenar muscles, adductor pollicis, long thumb flexor (FPL) and extensors | Thumb opposition, opening, pinch and IP control. |

See [forearm muscles](https://www.ncbi.nlm.nih.gov/books/NBK536975/), [intrinsic hand anatomy](https://pmc.ncbi.nlm.nih.gov/articles/PMC10508329/), and [the lumbricals](https://www.ncbi.nlm.nih.gov/sites/books/NBK534876/). The controller acts in joint space. Its fitted local finger transform regularizes index and middle DIP change toward 0.77 and 0.75 times PIP change. The free curl preset also uses 0.75 for ring and 0.57 for little, following [a glove study of fist closure](https://pubmed.ncbi.nlm.nih.gov/21452110/). Loaded pinch can straighten a DIP, so these are soft preferences or presets.

The reversible [tendon transform](tendons.py) uses measured linear digital moment arms from [Franko et al., Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC3124620/). It maps angle changes in radians to estimated shortening in millimetres using a dot product with the moment-arm row. For the index, FDS uses (16.78, 9.07, 0), FDP uses (15.48, 10.71, 7.71). A third coordinate, MCP minus PIP minus DIP, preserves the intrinsic shape so the reduction is invertible. For the thumb the rows are (16.63, 11.74) and the angle difference. [Equivalent motor columns](runs/drives.csv) and [excursion spans](runs/tendons.json) accompany the direct angle solver. This estimates digital travel only. It excludes pulley changes, wrist excursion, muscle forces, activation dynamics and fatigue.

## Grasp and contact mechanics

1. [Fit the tripod](fit.py). Constrained least squares balances a posture prior against shaft clearance, adjacent finger distance, nail orientation, three pad contacts and clearance above the page. For a 7.4 mm barrel the solution places thumb, index and middle centers near axial stations 33.9, 37.2 and 20.7 mm. The shaft rises about 55.1° from the paper. The first web supports it at 71 mm. The grip is already seated at the start.
2. [Reduce the mechanics](contact.py). Treat a 6 g pencil as a small, rigid displacement about an anchor 32 mm up the shaft. At each station, the vector displacement is translation plus the cross product of infinitesimal rotation and lever arm. Stack the four 3×6 Jacobians in J. Put the four contact stiffness matrices on the diagonal of K. Store H = (Jᵀ K J)⁻¹ and W = H Jᵀ K. A baseline preload correction balances gravity and net torque in the reference pose. The contact stiffness is 0.80 N/mm tangentially and 1.33 N/mm normally at each digit. The web has weaker shaft-parallel stiffness. These are engineering assumptions.
3. [Advance the tissue](solver.h). At 240 Hz, compute the finger pad displacements relative to the moving wrist frame. Each patch has a three-component viscoelastic memory. With bone displacement d and lag m, the free pencil displacement is W(d + 0.29m). The stored force responds to deformation minus 0.29m. The update is m ← m + 0.126(e − m), where e is the current relative patch deformation after paper loading. This is a linearized standard linear solid around a preloaded contact. Human pulp has [nonlinear rate-dependent behavior](https://pubmed.ncbi.nlm.nih.gov/12600340/). No material parameters were measured on a person.
4. **Solve contact.** T maps pencil displacement to the point. The compliance there is T H Tᵀ, rotated into the current frame. A vertical reaction acts along the paper normal with a regularized drag component opposite free sliding velocity, coefficient 0.18. The reaction is zero above the page. Below it, divide free penetration by the normal response to one unit of load to project the tip back to the plane. Recompute displacement and the patch loads. The three finished portraits stayed in positive normal compression. Peak required tangential-to-normal ratio was 0.709 against an assumed 0.85 sticking limit. Outside this regime the simulator warns but does not integrate slip, rolling contact changes or dropping the tool.
5. **Render.** The GPU step evolves 12 patch displacement components and calculates the tip and all 26 angles. [The visible surface](surface.cpp) reconstructs a smooth palm, tapered digits, web and forearm. Its skin follows local bone frames and pad shear, conforms to the barrel with a small rim displacement, and shows a qualitative contact heat overlay. The film mesh has 102,366 vertices and 204,736 triangles. The browser uses 33,570 vertices. Surface detail and normals are one-way display reconstruction. The four reduced contacts provide mechanical feedback. The model omits bulk finite elements, whole-body collision, full forearm muscle routing and dynamic pencil inertia.
6. **Deposit graphite.** [The renderer](graphite.h) accepts only projected point xyz and normal load. Each simulated sweep deposits a pressure-dependent graphite footprint with paper grain. A positive mark requires about 0.02 N. The output is never repaired or composited with the desired contour. The illustrated paper grain, sound, camera, nails and pencil materials are procedural.

Checks include all ten recorded trajectories plus [661 mesh samples](runs/surface.json) selected uniformly and at telemetry extrema. The latter file reports nearest distances in the thumb, index, middle and web bands, then lowest skin height, in mm. The surface projection has a 3.73 mm envelope around the shaft. These are implementation checks, not independent validation of the material fit.

## Drawing and program regression

The grip choice follows the [dynamic tripod description](https://stacks.cdc.gov/view/cdc/248681/cdc_248681_DS1.pdf#page=17) and [an artist's discussion of drawing grips](https://adriancooke.ie/learning-resources/free-tutorials/drawing-set-up/). It suits detail work. A published [three-finger writing pressure measurement](https://www.jstage.jst.go.jp/article/jjrm1964/9/2/9_2_98/_pdf#page=1) informed the order of magnitude for preload. An artist can use other grasps for broad strokes. No hand videos were fitted. The motion split comes from [drawing kinematics across scales](https://pmc.ncbi.nlm.nih.gov/articles/PMC6569060/), which associate larger movements with the proximal joints and precision with distal movement. [DifferSketching](https://arxiv.org/abs/2209.08791) informed the study of pause intervals and mark variation. Its normalized stylus pressure is not a force measurement in newtons.

The program takes desired XY, pressure and lift. Separate low-pass filters with coefficients 0.049 and 0.23 define wrist and digit motion bands. A regularized inverse of the rotational Jacobian maps the wrist band to three angles. A second inverse minimizes joint motion, DIP coupling error and pad strain to obtain three digital modes at the fitted grip. Digital displacement is limited to 1.16 mm before adding lift and grip squeeze. The translation stage follows the remaining motion. The arm, wrist and digital actuators follow their commands with response fractions 0.153, 0.27 and 0.48 per step.

### Which parts were discovered?

- **Supplied** — the anatomy, reduced equations, time step, coordinates, filters, candidate operator family and curriculum, score function, original portrait primitives, camera and sound. [Lesson](lesson.py), [manga](manga.py) and [alternate styles](styles.py) are editable. The planner samples arcs, splines and hatches, adds small correlated variation to the goal, eases endpoints, varies load and schedules actual lifts. It never sees a ground-truth raster.
- **Optimized** — the grip, local inverse kinematics and the [controller programs](runs/search.json). Inspired by [Sakana AI's AutoSim](https://github.com/SakanaAI/AutoSim), [the search](search.py) tests explicit program variants in a restricted grammar. It is narrower than open-ended code generation. Routes are unlocked in stages. Optional terms can be added or deleted by setting their coefficients, and continuous values are perturbed, replaced or retained. Each population keeps 16 of 512 candidates. The 25 populations plus baseline produce 12,801 evaluations, including repeated elites. Each runs four orientations or scales of the calibration drill. Search never uses the seven drawings or their review scores.
- **Selected policy** — lead the base by 5.534 ticks using a centered six-tick difference, correct curvature with gain 5.202, split motion with wrist and finger gains 0.369 and 0.120, share 31.8% of the clipped lift with digits, predict elastic offset and drag, and correct previous tracking and load errors. The policy uses three future samples of the planned stroke. It is not a blind reflex.
- **Independent formula experiment** — [micro.py](micro.py) locks translation and all three forearm and wrist angles. The simulator receives only three digital-mode commands. It generates calibration observations from 8,800 synthetic drive samples and validates proposed inverse formulas on a different 1,800-sample signal. Greedy forward selection fits linear combinations of nonlinear terms and tests them in the forward model. Of 549 candidate expansions, the accepted program uses 18 features including differences, pressure memory, products and direction-dependent drag. Exact coefficients are in [micro.json](runs/micro.json). A five-stroke miniature eye was reserved for evaluation. Fixed-base RMS error fell from 0.1011 to 0.0072 mm against a direct command with constant compliance. This experiment ran locally after the main review.

### Measurement

The search cost combines XY RMS, load RMS, failed and stray contacts, base speed and penalties for friction demand or poor clearance. Coefficients and masks live in [search.py](search.py) and [kernel.cu](kernel.cu). For the separate [reported metrics](run.py), requested contact means target force above 0.055 N and an observed miss means actual force below 0.035 N. Stray contacts use planned altitude above 0.18 mm. XY RMS is computed on all requested samples, including misses. [Per-paper values](runs/pages.json) include each image hash. [Held-out values](runs/check.json) include CPU to GPU differences.

[Performance data](runs/performance.json) show a median of about 244 million aggregate model steps/s on the RTX PRO 6000 Blackwell in 25 batches of 2,048 independent lanes. This is a parallel throughput measure for the reduced solver, including launch and synchronization and excluding rendering, transfers, initialization and idle pacing. A single drawing cannot exploit that amount of parallelism. A local single-thread native run of Nova took about 9–10 ms for the 42,061 mechanical samples with prebuilt goals. Skin reconstruction, graphics and file encoding are separate costs. These numbers are specific to this run.
