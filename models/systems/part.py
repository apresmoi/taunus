"""What build.py needs to know about a part."""
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Part:
    node: str
    name: str
    es: str
    mesh: object                     # in millimetres, in the car's axes; for a shared mesh around its own origin
    material: str
    exact: str                       # manual, catalogue, scan, drawing or estimated
    source: str
    explode: tuple
    step: int
    catalogue: list = field(default_factory=list)       # (page, number on the drawing)
    id: str = ""                     # the same for equal parts in different places
    shared: str = ""                 # name of the mesh that equal parts share
    place: object = None             # 4 x 4 matrix, millimetres, for a shared mesh


def at(origin, axes=np.eye(3)):
    """Matrix that puts a shared mesh in its place."""
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = axes, origin
    return m
