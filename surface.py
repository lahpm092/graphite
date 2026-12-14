from model import *
from skimage.measure import marching_cubes


class Vector(ct.Structure):
    _fields_ = [(n, ct.c_float) for n in "xyz"]


def mesh(scale=1.45, path="build/mesh.npz"):
    # Skip sampling empty space at native animation resolution.
    base = np.array([-61, -285, -53.0])
    shape = np.ceil(np.array([135, 433, 127]) / scale).astype(int)
    a = np.empty(tuple(shape), "f")
    lib.volume(addr(a), *map(int, shape), Vector(*base), ct.c_float(scale))
    v, faces, n, d = marching_cubes(a, level=0, allow_degenerate=False)
    print("surface", v.shape, faces.shape)
    v = np.asarray(v * scale + base, "f", order="C")
    f = np.asarray(faces, "i", order="C")
    np.savez(path, verts=v, faces=f)


if __name__ == "__main__":
    mesh(1.14)
