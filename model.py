import numpy as np
import ctypes as ct
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
lib = ct.CDLL("./build/hand.so")


def addr(x):
    assert x.flags.c_contiguous and x.dtype == np.float32
    return ct.c_void_p(x.ctypes.data)


def bones(q, project=False):
    q = np.ascontiguousarray(q, np.float32).reshape(-1, 26)
    out = np.empty((len(q), 34, 3), np.float32)
    lib.joints(addr(q), addr(out), len(q), int(project))
    return out


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def basis(u):
    a = unit(np.array([1, 0, 0]) - u[0] * u)
    return np.array([a, np.cross(u, a), u])


def grip(x):
    h = bones(x[:26])[0].astype(float)
    origin = x[26:29]
    p = h[:26] + origin
    tip = np.array([*x[29:31], 0])
    u = unit(np.array([*x[31:33], 1]))
    return p, h[26:31], tip, u
