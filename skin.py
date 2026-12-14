from model import *
import time


def prepare():
    data = np.load("build/mesh.npz")
    verts, faces = data["verts"], data["faces"]
    lib.bind_hand(addr(verts), len(verts), ct.c_void_p(faces.ctypes.data), len(faces))
    return verts, faces


def deform(f, n):
    a = np.empty((n, 9), "f")
    lib.deform(addr(f), addr(a))
    return a


if __name__ == "__main__":
    verts, faces = prepare()
    f = np.load("runs/pages.npz")["nova"][210]
    a = deform(f, len(verts))
    s = time.perf_counter()
    for i in range(16):
        a = deform(f, len(verts))
    print("verts/s", len(a) * 16 / (time.perf_counter() - s))
    print(a.min(axis=0), a.max(axis=0), a[a[:, 2].argmax()])
