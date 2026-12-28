"""What is known about one part of the group."""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Part:
    key: str                    # node in the .glb
    name: str
    es: str
    shape: Any                  # a mesh or solid, or for a part that the car has several times a function that makes it. Or {material: mesh or solid},
                                # where "orange plastic @speed" is orange plastic that moves by itself, by that mark
    material: str
    exact: str                  # manual, catalogue, scan, drawing or estimated
    source: str
    catalogue: list = field(default_factory=list)       # (page, figure)
    id: str = ""
    place: Any = None           # the frame that shape stands in, when it is a function
    door: str = ""              # driver or passenger, for what swings with that door
    crease: float = 50          # edges sharper than this are drawn sharp, degrees
    moves: dict = field(default_factory=dict)           # by the mark: how it moves, from turning() or sliding()


def turning(frame, spot, drawn, scale):
    """A needle about the z axis of a frame. `drawn` is how it stands in the model, in degrees, and scale has (value, degrees)."""
    return {"point": (frame(*spot, 0) / 1000).round(5).tolist(), "about": frame.way(0, 0, 1).round(6).tolist(), "drawn": drawn, "scale": [list(map(float, pair)) for pair in scale]}


def sliding(way, scale):
    """Or one that slides, from where the model has it: (value, millimetres)."""
    return {"along": way.round(6).tolist(), "drawn": 0, "scale": [[float(value), far / 1000] for value, far in scale]}
