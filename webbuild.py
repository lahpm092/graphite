"""Pack the mechanical model, a decimated display mesh and seven motor scores in one offline file."""

from pathlib import Path
import sys, os, subprocess, json, gzip, base64
import numpy as np

root = Path(__file__).resolve().parent
os.chdir(root)


def compile_web():
    headers = [
        "webglue.h",
        "anatomy.h",
        "constants.h",
        "solver.h",
        "graphite.h",
        "surface.cpp",
        "render.cpp",
        "webglue.cpp",
    ]
    code = "\n".join(
        line
        for name in headers
        for line in Path(name).read_text().splitlines()
        if not line.startswith(("#include", "#pragma once"))
    )
    Path("build/view.cpp").write_text(code)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "ziglang",
            "c++",
            "-std=c++17",
            "-O3",
            "-fno-exceptions",
            "-fno-rtti",
            "-ffreestanding",
            "-target",
            "wasm32-freestanding",
            "-nostdlib",
            "-Wl,--no-entry",
            "-Wl,--export-dynamic",
            "-s",
            "build/view.cpp",
            "-o",
            "build/view.wasm",
        ],
        check=True,
    )


from motion import rotation


def pack():
    z = np.load("runs/pages.npz")
    mesh = np.load("build/light.npz")
    vertices = mesh["verts"]
    faces = mesh["faces"]
    assert len(vertices) < 45000
    rules = json.load(open("runs/search.json"))["steps"]
    stats = json.load(open("runs/pages.json"))
    review = json.load(open("review.json"))

    def encode(data):
        return base64.b64encode(gzip.compress(data, compresslevel=6, mtime=0)).decode()

    geometry = vertices.tobytes() + faces.tobytes()
    Path("build/light.bin").write_bytes(geometry)
    info = dict(shape=[len(vertices), len(faces)], right=[*rotation[0], 0], up=[*(-rotation[1]), 0], runs=[])
    tapes = {}
    for name in review["scores"]:
        x = z[name + "_keys"].tobytes()
        tapes[name] = encode(x)
        Path("build/" + name + ".bin").write_bytes(x)
        z[name][:, [29, 30, 31, 35]].tofile("build/" + name + ".ref")
        info["runs"].append([name, len(z[name]), rules[stats[name]["rule"]]])
    Path("build/test.json").write_text(json.dumps(info))
    from tendons import basis

    source = dict(
        info=info,
        drives=basis.tolist(),
        wasm=encode(Path("build/view.wasm").read_bytes()),
        mesh=encode(geometry),
        tapes=tapes,
        rules=rules,
        stats=stats,
        scores=review["scores"],
    )
    Path("build/data.js").write_text("const data=" + json.dumps(source, separators=(",", ":")) + ";")


def finish():
    markup = (
        Path("lab.html")
        .read_text()
        .replace("/*DATA*/", Path("build/data.js").read_text())
        .replace("/*CODE*/", Path("lab.js").read_text())
    )
    Path("output/Graphite.html").write_text(markup)


if __name__ == "__main__":
    compile_web()
    if not Path("build/light.npz").exists():
        import surface

        surface.mesh(1.99, "build/light.npz")
    pack()
    finish()
