# Running Graphite

## Play and inspect

Open the [live lab](https://lahpm092.github.io/graphite/) or [download the HTML](https://github.com/lahpm092/graphite/releases/download/v1.0.0/Graphite.html) and open it locally. GitHub’s source viewer displays the HTML as code. No installation is needed. [The range table](runs/angles.csv) maps CSV columns to degree coordinates. For a first look at the original traces, load `runs/pages.npz` with NumPy and select `nova`, `peach`, `squall`, `touch`, `lift`, `wrist`, `contour`, `lab0`, `lab1` or `lab4`. Each name plus `_keys` contains the input. The three lab traces hold the 27-stroke plan fixed.

## Native simulation on a CPU

The reference build used macOS, Python 3.12, Bash, a C++17 compiler named `c++` and `uv`. The CPU path is designed for Unix-like systems. Linux and WSL have not been independently tested. Use a recent Node.js for the optional browser solver tests. Only the CUDA path described below needs a Windows GPU host.

```sh
git clone https://github.com/lahpm092/graphite.git
cd graphite
uv venv --python 3.12
uv pip install -r requirements.txt
./make.sh
./py experiment.py
```

Open `build/orbit_full.png` and compare it with `build/orbit_no_lift.png`. The native solver also saves all frames. See the [motion guide](EXTENDING.md) to turn this into your own task. If you use standard Python tooling, replace both uv commands with `python3.12 -m venv .venv` and `.venv/bin/python -m pip install -r requirements.txt`.

### Search on one CPU thread

```sh
./py search.py --cpu
./py experiment.py build/search/search.json
```

This runs all 12,801 evaluations, including retained elites. The CPU backend compiles the same scoring loop as the CUDA kernel. New results go to `build/search/`, leaving the original experiments in `runs/` untouched. Seed 8319 fixes proposal randomness. Floating-point differences can change which parents survive. One macOS CPU run reached 0.0125 mm held-out XY RMS, compared with 0.0141 mm for the recorded GPU policy. The published portraits and replay tests use the recorded policy.

### Verify the recordings

These commands refresh tracked reports and some generated files. Use a clean copy if you want to compare results with the original data.

```sh
./py check.py
./py validate.py
./py tendons.py
./py micro.py
./py surface.py
./py audit.py
```

`./py` sets numerical libraries to one thread and lowers process priority. `validate.py` checks the recorded images if present, recomputes contact and joint checks, and runs the counterfactual tests. It refreshes benchmark data. The shipped header `constants.h` contains the frozen grip. To refit it in a working copy, run `./py fit.py`, `./py contact.py` and `./make.sh`. This also creates the matrices needed for `tendons.py` if the archived fit files are absent. Re-fitting can alter floating-point results. To reprint the recorded papers from the frozen traces, use `./py export.py`. The delivery includes the original paper hashes from the review.

### Rebuild the viewer

```sh
uv pip install -r requirements-web.txt
./py webbuild.py
node webtest.cjs
```

The build uses Zig as a freestanding WebAssembly compiler. Node verifies per-coordinate and force agreement for all seven reviewed plans. The web module compiles the same solver and scan converter with bounded arrays. It renders on demand, limits animation refresh, and pauses when hidden. Its custom plan capacity is about 208 simulated seconds. Viewer draft input is converted to goals before the simulation. The displayed force is calculated from contact.

## RTX PRO 6000 over Tailscale

The optional GPU backend targets one Windows NVIDIA device at ordinal 0, compute capability 12.0, CUDA 13 NVRTC and Windows OpenSSH using cmd.exe. The reference experiment ran on an RTX PRO 6000 Blackwell. Use a dedicated writable working directory and the same Python dependencies. The Windows shell must have `nvidia-smi` on PATH. Set `NVRTC_DLL` on the **Windows host** to the absolute path of `nvrtc64_130_0.dll` alongside `nvrtc-builtins64_130.dll`. For example, in a Windows command prompt in a fresh checkout with Python 3.12 installed, substitute your actual DLL path.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
set "NVRTC_DLL=C:\path\to\nvrtc64_130_0.dll"
.venv\Scripts\python.exe cuda_run.py
.venv\Scripts\python.exe search.py
.venv\Scripts\python.exe record.py
```

These write to the working directory. Run the smoke test first and let a busy machine cool down if a gate stops the job. To use [rtx.sh](rtx.sh) instead, configure the variable in the Windows SSH environment so it survives a new login. The wrapper assumes an existing SSH alias and Python environment. It copies source files into the specified remote directory and overwrites same-named files there. Use forward slashes and paths without spaces for the remote wrapper. The destination below is an example.

```sh
export GRAPHITE_HOST=my-windows-host
export GRAPHITE_DIR=C:/Graphite
export GRAPHITE_PYTHON=C:/Graphite/.venv/Scripts/python.exe
./rtx.sh smoke
./rtx.sh search
./rtx.sh record
./rtx.sh fetch
```

Fetch copies results into `build/rtx/`. Try `./py experiment.py build/rtx/search.json` locally. The source is shared by the C++ host, NVRTC and WebAssembly builds. Search runs one independent state per GPU lane in launches spanning at most 128 time steps. A device check precedes work and recurs between population blocks. Host workers are capped at one and use below-normal priority on the RTX box. The runtime yields on observed load above 63% utilization, at least 72°C or at least 275 W, below 12 GiB free VRAM, below 8 GiB available physical or commit capacity, excessive batch time, or a failed check. These are conservative stop policies for this task. They cannot guarantee peak readings between samples. No global power settings or other jobs were changed. Direct CPU temperature telemetry was unavailable over SSH. The workload was brief and attached to the session.

One pass stopped when the utilization sampler read 85%. The writer now spaces out narrow recording batches. [Device readings](runs/health.jsonl) are snapshots of the entire shared machine, including initial attempts, with elapsed seconds restarting on each invocation. [Timing records](runs/speed.jsonl) cover kernel execution and synchronization. Communication, pacing, initialization, rasterization and video work are excluded. The final recording pass started and ended at 67°C and the maximum sampled GPU reading was 68°C. The final smoke check also measured 68°C. No job remains running.

## Video rebuild

The supplied edit uses the standard macOS Avenir Next, Avenir Next Condensed and Menlo fonts, FFmpeg with the VideoToolbox H.264 encoder, and the recorded RTX trajectories. Build the native library and run `./py surface.py` first. The original stereo music and synthesized pencil Foley require no internet connection or asset downloads.

```sh
./py reel.py
./py reel.py export
bash finish.sh
./py score.py micro
./py benchfilm.py
```

Run `./run-checks.sh` in a copy with both sets of Python dependencies and Node installed for an end-to-end numerical check and fresh viewer build. It refreshes local reports. Video encoding is separate.

## Frame format

Every recorded frame contains 56 float32 values. Angles are in degrees. Base, point and contact offsets are in mm. The point and shaft are in the hand's desk frame. Use `ink.sheet_marks` to map the point to the paper. Zero-based columns are inclusive below.

| Columns | Meaning |
|---|---|
| 0–25 | Joint vector in [angle order](runs/angles.csv) |
| 26–28 | Base translation |
| 29–31 | Pencil point |
| 32–34 | Unit vector from point toward eraser |
| 35 | Normal load on paper, N |
| 36–38 | Thumb, index and middle indentation, mm |
| 39–41 | Normal force for those three pads, N |
| 42–53 | Four xyz deformation vectors with the web last |
| 54 | Largest required finger shear to normal ratio |
| 55 | Estimated minimum little-finger pad or distal hinge clearance |

The input tape contains desired x, y, load and lift at the same rate. `micro.npz` uses a separate experiment format. Its keys are desired x, y, z, load. Its commands are three digital-mode amplitudes. `initial.npz` preserves the first reviewed paper orientation. Its image files live under `output/initial`. Use `pages.npz` for the final edit.
