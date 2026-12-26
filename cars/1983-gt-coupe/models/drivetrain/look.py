"""Pictures of the finished drivetrain.glb. Usage: look.py [name ...]; without names it draws them all into checks/."""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

import view

HERE = Path(__file__).resolve().parent


def read_glb(path):
    """[(node name, vertices in metres in the car's frame, faces, colour as seen)]"""
    data = Path(path).read_bytes()
    n = struct.unpack("<I", data[12:16])[0]
    doc, blob = json.loads(data[20:20 + n]), data[28 + n:]

    def array(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        kind = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
        wide = {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.frombuffer(blob, kind, a["count"] * wide, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, wide)

    out = []
    for node in doc["nodes"]:
        p = doc["meshes"][node["mesh"]]["primitives"][0]
        v, f = array(p["attributes"]["POSITION"]).astype(float), array(p["indices"]).reshape(-1, 3).astype(np.int64)
        if "matrix" in node:
            m = np.array(node["matrix"]).reshape(4, 4).T
            v = v @ m[:3, :3].T + m[:3, 3]
        elif "translation" in node or "rotation" in node or "scale" in node:       # as the other groups write it
            v = Rotation.from_quat(node.get("rotation", (0, 0, 0, 1))).apply(v * node.get("scale", (1, 1, 1))) + node.get("translation", (0, 0, 0))
        c = np.array(doc["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorFactor"][:3])
        out.append((node["name"], v, f, np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)))
    return out


def load(exploded=0.0, only=None, without=()):
    info = json.loads((HERE / "drivetrain.json").read_text())["parts"]
    return [(v + np.array(info[n]["explode"]) * exploded, f, c) for n, v, f, c in read_glb(HERE / "drivetrain.glb") if (only is None or only(n)) and not any(w in n for w in without)]


def save(name, image):
    (HERE / "checks").mkdir(exist_ok=True)
    Image.fromarray(image).save(HERE / "checks" / f"{name}.png")
    print(HERE / "checks" / f"{name}.png", image.shape)


GEARBOX = lambda n: not any(w in n for w in ("rear-axle", "rear-", "half-shaft", "wheel-bearing", "propshaft", "handbrake", "pinion", "crown", "differential", "spider", "side-gear", "cross-pin", "lever")) or n in ("gear-lever", "gear-knob", "reverse-lever", "propshaft-slip-yoke", "reverse-light-switch", "gearbox-rear-seal")

PICTURES = {
    "assembled": lambda: view.draw(load(), view.Lens((2.6, 1.7, -3.0), (0, .28, -.25), 36, (2000, 1250)))[0],
    "assembled-front": lambda: view.draw(load(), view.Lens((-2.5, 1.5, 2.6), (0, .28, -.15), 38, (2000, 1250)))[0],
    "below": lambda: view.draw(load(), view.Straight((0, .3, -.12), (0, 1, 0), 2.75, (2000, 1250), up=(1, 0, 0)))[0],
    "side": lambda: view.draw(load(), view.Straight((0, .38, -.12), (-1, 0, 0), 2.75, (2000, 720)))[0],
    "exploded": lambda: view.draw(load(1.0), view.Lens((3.4, 2.3, -4.2), (0, .35, -.35), 40, (2400, 1500)))[0],
    "cut": lambda: view.draw(load(), view.Straight((0, .36, .43), (-1, 0, 0), 1.42, (2400, 860)), cut=((1, 0, 0), .006))[0],
}

if __name__ == "__main__":
    for name in sys.argv[1:] or PICTURES:
        save(name, PICTURES[name]())
