"""Single-threaded backend for search.py. Share the CUDA score loop with C++."""
import numpy as np
from run import lib, addr, simulate


def launch():
    print("Using one CPU thread. Outputs go to build/search/.")


def guard():
    # GPU telemetry does not apply to this synchronous CPU runner.
    pass


def batch(tapes, rules, record=False):
    tapes = np.ascontiguousarray(tapes, dtype="f")
    rules = np.ascontiguousarray(rules, dtype="f")
    if tapes.ndim != 3 or tapes.shape[2] != 4 or rules.ndim != 2 or rules.shape[1] != 15:
        raise ValueError("Expected tapes[B,T,4] and rules[P,15]")
    count, n, _ = tapes.shape
    jobs = len(rules) * count
    if not (0 < jobs <= 8192 and 0 < n <= 1000000):
        raise ValueError("Invalid batch size")
    if record:
        if n * jobs * 224 > 80_000_000:
            raise ValueError("Recording too large")
        return np.stack([simulate(t, r) for r in rules for t in tapes])
    padded = np.pad(tapes, ((0, 0), (3, 3), (0, 0)), mode="edge")
    scores = np.empty((len(rules), count, 8), dtype="f")
    lib.evaluate_cpu(addr(padded), addr(rules), n, jobs, count, addr(scores))
    if not np.isfinite(scores).all() or (scores[:, :, 7] == 0).any():
        raise ValueError("Non-finite scores or empty contact mask")
    return scores
