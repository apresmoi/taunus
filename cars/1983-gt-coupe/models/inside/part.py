"""What is known about one part of the group."""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Part:
    key: str                    # node in the .glb
    name: str
    es: str
    shape: Any                  # a mesh or solid, or for a part that the car has several times a function that makes it
    material: str
    exact: str                  # manual, catalogue, scan, drawing or estimated
    source: str
    catalogue: list = field(default_factory=list)       # (page, figure)
    id: str = ""
    place: Any = None           # the frame that shape stands in, when it is a function
    door: str = ""              # driver or passenger, for what swings with that door
    crease: float = 50          # edges sharper than this are drawn sharp, degrees
