"""Curriculum. Matching 'lab' runs isolate controller effects on identical goals."""

from styles import *
from lesson import study
from manga import make


def pages():
    return [
        ("touch", study(), "touch"),
        ("lift", study(), "lift"),
        ("wrist", study(1), "wrist"),
        ("contour", make(0), "tripod"),
        ("nova", make(), "inverse"),
        ("squall", squall(), "inverse"),
        ("peach", peach(), "inverse"),
        ("lab0", study(1), "touch"),
        ("lab1", study(1), "lift"),
        ("lab4", study(1), "inverse"),
    ]
