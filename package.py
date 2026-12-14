"""Bundle only the project, with a checksum manifest and a single portable root."""

from pathlib import Path
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
import hashlib
import re
import subprocess

directory = Path(__file__).resolve().parent


def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def package():
    # Only tracked files and the two optional release films belong in an archive.
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=directory).decode().split("\0")
    files = [directory / name for name in names if name]
    for film in ("Graphite.mp4", "Only_fingers.mp4"):
        path = directory / "output" / film
        if path.is_file() and path not in files:
            files.append(path)
    for doc in directory.glob("*.md"):
        for path in re.findall(r"\]\(([^\)]+)\)", doc.read_text()):
            if not path.startswith("https://"):
                assert (directory / path.split("#")[0]) in files, path
    manifest = directory / "CHECKSUMS.sha256"
    manifest.write_text("".join(f"{digest(p)}  {p.relative_to(directory)}\n" for p in sorted(files)))
    with ZipFile(directory / "Graphite.zip", "w") as z:
        for p in sorted([*files, manifest]):
            mode = ZIP_STORED if p.suffix in [".png", ".jpg", ".npz", ".mp4"] else ZIP_DEFLATED
            z.write(p, "Graphite/" + str(p.relative_to(directory)), mode)
    with ZipFile(directory / "Graphite.zip") as z:
        assert z.testzip() is None
        print("Verified", len(z.namelist()), "entries")


if __name__ == "__main__":
    package()
