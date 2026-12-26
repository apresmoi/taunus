"""What build.py needs to know about a part."""
from dataclasses import dataclass, field

from sheet import mirrored


@dataclass
class Part:
    node: str
    name: str
    es: str
    shape: object                    # manifold3d.Manifold in millimetres, in the car's axes
    material: str
    exact: str                       # manual, catalogue, scan, drawing or estimated
    source: str
    explode: tuple
    step: int
    catalogue: list = field(default_factory=list)       # (page, number on the drawing)
    id: str = ""                     # the same for equal parts in different places


def pair(node, name, es, shape, material, exact, source, explode, step, catalogue=((), ()), id="", right=None):
    """The same part on both sides. catalogue: numbers for left and right. right: another shape for the passenger's side."""
    x, y, z = explode
    on_left, on_right = catalogue or ((), ())
    yield Part(f"{node}-left", f"{name}, left", f"{es} izquierdo", shape, material, exact, source, explode, step, list(on_left), id or node)
    yield Part(f"{node}-right", f"{name}, right", f"{es} derecho", right if right is not None else mirrored(shape), material, exact, source, (-x, y, z), step, list(on_right), id or node)
