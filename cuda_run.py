"""Tiny bounded NVRTC driver. No torch import, service, device or driver setting changes."""

import os, time, subprocess, json, ctypes as c

for k in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]:
    os.environ[k] = "1"
start = time.monotonic()
if os.name == "nt":
    k32 = c.windll.kernel32
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)

    class Mem(c.Structure):
        _fields_ = [("size", c.c_uint), ("pct", c.c_uint)] + [(s, c.c_uint64) for s in "abcdefgh"]


import numpy as np

P = c.c_void_p
U = c.c_uint64
I = c.c_int


def guard():
    if os.name != "nt":
        raise RuntimeError("CUDA runner requires Windows. Use ./py search.py --cpu on macOS or Linux.")
    mem = Mem()
    mem.size = 64
    if not k32.GlobalMemoryStatusEx(c.byref(mem)) or min(mem.b, mem.d) < 8 << 30:
        raise RuntimeError("host memory gate")
    info = (
        subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=temperature.gpu,utilization.gpu,power.draw,memory.free",
                "--format=csv,noheader,nounits",
            ],
            timeout=6,
        )
        .decode()
        .splitlines()[0]
    )
    t, busy, power, free = [float(v) for v in info.split(",")]
    row = dict(
        elapsed=round(time.monotonic() - start, 3),
        gpu_C=t,
        util_pct=busy,
        watts=power,
        free_MiB=free,
        ram_free_MiB=mem.b >> 20,
    )
    print(row, flush=True)
    with open("health.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    if t >= 72 or busy > 63 or power >= 275 or free < 12288 or time.monotonic() - start > 140:
        raise RuntimeError("yield to shared workstation")


def ck(v):
    if v:
        raise RuntimeError("driver code " + str(v))


def launch():
    global drv, fun
    guard()
    dll = os.environ.get("NVRTC_DLL")
    if not dll:
        raise RuntimeError("Set NVRTC_DLL to the full path of nvrtc64_130_0.dll on the GPU host")
    path = os.add_dll_directory(os.path.dirname(dll))
    os.environ["PATH"] = os.path.dirname(dll) + os.pathsep + os.environ["PATH"]
    builtins = c.WinDLL(os.path.join(os.path.dirname(dll), "nvrtc-builtins64_130.dll"))
    nv = c.WinDLL(dll)
    drv = c.WinDLL("nvcuda.dll")
    source = "#define RO __device__ __constant__\n"
    for name in ["anatomy.h", "constants.h", "solver.h", "kernel.cu"]:
        source += (
            "\n".join(
                s
                for s in open(name, encoding="utf8").read().splitlines()
                if not s.startswith(("#pragma once", '#include "'))
            )
            + "\n"
        )
    prg = P()
    ck(nv.nvrtcCreateProgram(c.byref(prg), source.encode(), b"graph.cu", 0, None, None))
    args = (c.c_char_p * 2)(b"--gpu-architecture=sm_120", b"--std=c++17")
    result = nv.nvrtcCompileProgram(prg, 2, args)
    size = U()
    ck(nv.nvrtcGetProgramLogSize(prg, c.byref(size)))
    log = c.create_string_buffer(size.value)
    nv.nvrtcGetProgramLog(prg, log)
    print(log.value.decode()[:800], flush=True)
    ck(result)
    ck(nv.nvrtcGetCUBINSize(prg, c.byref(size)))
    buf = c.create_string_buffer(size.value)
    ck(nv.nvrtcGetCUBIN(prg, buf))
    ck(nv.nvrtcDestroyProgram(c.byref(prg)))
    ck(drv.cuInit(0))
    ctx = P()
    ck(drv.cuDevicePrimaryCtxRetain(c.byref(ctx), 0))
    ck(drv.cuCtxSetCurrent(ctx))
    mod = P()
    ck(drv.cuModuleLoadData(c.byref(mod), buf))
    fun = P()
    ck(drv.cuModuleGetFunction(c.byref(fun), mod, b"batch"))
    guard()


def batch(tapes, rules, record=False):
    tapes = np.ascontiguousarray(tapes, "f")
    rules = np.ascontiguousarray(rules, "f")
    assert tapes.ndim == 3 and tapes.shape[2] == 4 and rules.shape[1] == 15
    count = len(tapes)
    n = tapes.shape[1]
    tapes = np.pad(tapes, ((0, 0), (3, 3), (0, 0)), mode="edge")
    jobs = len(rules) * count
    assert jobs <= 8192 and (not record or n * jobs * 224 < 80e6)
    bufs = []

    def alloc(sz, data=None):
        dv = U()
        ck(drv.cuMemAlloc_v2(c.byref(dv), U(sz)))
        bufs.append(dv)
        if data is not None:
            ck(drv.cuMemcpyHtoD_v2(dv, P(data.ctypes.data), U(sz)))
        return dv

    try:
        d = alloc(tapes.nbytes, tapes)
        r = alloc(rules.nbytes, rules)
        states = alloc(256 * jobs)
        out = alloc(224 * jobs * n if record else 224)
        sc = alloc(32 * jobs)
        dt = 0
        peak = 0
        for a in range(0, n, 128):
            args = [d, r, states, out, I(n), I(jobs), I(a), I(min(n, a + 128)), I(record), I(count), sc]
            arr = (P * len(args))(*[c.addressof(v) for v in args])
            tic = time.perf_counter()
            ck(drv.cuLaunchKernel(fun, (jobs + 63) // 64, 1, 1, 64, 1, 1, 0, None, arr, None))
            ck(drv.cuCtxSynchronize())
            a = time.perf_counter() - tic
            dt += a
            peak = max(a, peak)
            if peak > 0.20:
                raise RuntimeError("kernel over 200 ms")
            if record and (len(rules) < 10):
                time.sleep(min(0.05, a * 3.5))
            if dt > 0.8:
                raise RuntimeError("batch time guard")
        st = np.empty((jobs, 8), "f")
        ck(drv.cuMemcpyDtoH_v2(P(st.ctypes.data), sc, U(st.nbytes)))
        if not np.isfinite(st).all():
            raise ValueError("non-finite simulation")
        metrics = dict(jobs=jobs, ticks=n, run_s=dt, max_launch_s=peak, ticks_s=n * jobs / dt, record=record)
        with open("speed.jsonl", "a") as f:
            f.write(json.dumps(metrics) + "\n")
        if record:
            frames = np.empty((jobs, n, 56), "f")
            ck(drv.cuMemcpyDtoH_v2(P(frames.ctypes.data), out, U(frames.nbytes)))
            assert np.isfinite(frames).all()
            return frames
        return st.reshape(-1, count, 8)
    finally:
        for d in bufs:
            ck(drv.cuMemFree_v2(d))


if __name__ == "__main__":
    from motion import testset

    launch()
    k, _ = testset().plan()
    rules = [[1, 1, 0, 5.4, 2, 0.7, 0.6, 1, 1, 0.42, 0.4, 0.1, 0, 0, 0.52]]
    print(batch([k], rules * 1024)[0])
    out = batch([k], rules, True)
    print(out[0, -1])
    guard()
