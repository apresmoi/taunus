"""Reads the models' .glb files, and writes them again with a place in an image for every corner of their triangles."""
import json
import struct

import numpy as np
from scipy.spatial.transform import Rotation

KINDS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
SHORT, LONG, FLOAT, CORNERS, TRIANGLES = 5123, 5125, 5126, 34962, 34963
JSON_CHUNK, BINARY_CHUNK = 0x4E4F534A, 0x004E4942


class Glb:
    def __init__(self, path):
        data = path.read_bytes()
        length = struct.unpack("<I", data[12:16])[0]
        self.scene = json.loads(data[20:20 + length])
        self.binary = data[28 + length:]

    def array(self, number):
        """The values of an accessor, one row each."""
        accessor = self.scene["accessors"][number]
        view = self.scene["bufferViews"][accessor["bufferView"]]
        kind, width = np.dtype(KINDS[accessor["componentType"]]), WIDTHS[accessor["type"]]
        start, step = view.get("byteOffset", 0) + accessor.get("byteOffset", 0), view.get("byteStride", kind.itemsize * width)
        shape, strides = (accessor["count"], width), (step, kind.itemsize)
        return np.ndarray(shape, kind, self.binary, start, strides).copy()

    def places(self):
        """Where each node is in the car: a 4 x 4 matrix for every one of them."""
        nodes, places = self.scene["nodes"], {}

        def visit(number, above):
            node = nodes[number]
            here = np.eye(4)
            if "matrix" in node:
                here = np.array(node["matrix"], float).reshape(4, 4).T
            else:
                here[:3, :3] = Rotation.from_quat(node.get("rotation", (0, 0, 0, 1))).as_matrix() * node.get("scale", (1, 1, 1))
                here[:3, 3] = node.get("translation", (0, 0, 0))
            places[number] = above @ here
            for child in node.get("children", []):
                visit(child, places[number])

        for number in self.scene["scenes"][self.scene.get("scene", 0)]["nodes"]:
            visit(number, np.eye(4))
        return places

    def save(self, path, unfolded):
        """A copy in which some triangle sets are replaced. `unfolded` has, for (mesh, primitive), which old corner each new
        one is, the triangles between the new ones, and their places in the image, (0, 0) at its top left."""
        scene, old = json.loads(json.dumps(self.scene)), self.scene["accessors"]
        replaced = {}
        for (mesh, primitive), (corners, triangles, places) in unfolded.items():
            entry = scene["meshes"][mesh]["primitives"][primitive]
            for name, number in entry["attributes"].items():
                replaced[number] = self.array(number)[corners]
            replaced[entry["indices"]] = triangles.reshape(-1, 1)
            entry["attributes"]["TEXCOORD_0"] = len(scene["accessors"])
            replaced[len(scene["accessors"])] = places.astype(np.float32)
            scene["accessors"].append({"componentType": FLOAT, "type": "VEC2"})
        views, chunks, length = [], [], 0
        for number, accessor in enumerate(scene["accessors"]):
            triangles = accessor["type"] == "SCALAR"
            values = replaced.get(number, self.array(number) if number < len(old) else None)
            if triangles:
                accessor["componentType"] = SHORT if values.max(initial=0) < 65535 else LONG
                values = values.astype(KINDS[accessor["componentType"]])
            if number in replaced:
                accessor["count"] = len(values)
                if "min" in accessor:
                    accessor["min"], accessor["max"] = values.min(0).tolist(), values.max(0).tolist()
            accessor["bufferView"] = len(views)
            accessor.pop("byteOffset", None)
            data = values.tobytes()
            views.append({"buffer": 0, "byteOffset": length, "byteLength": len(data), "target": TRIANGLES if triangles else CORNERS})
            data += b"\0" * (-len(data) % 4)
            chunks.append(data)
            length += len(data)
        scene["bufferViews"], scene["buffers"] = views, [{"byteLength": length}]
        text = json.dumps(scene, ensure_ascii=False, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as file:
            file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + length))
            file.write(struct.pack("<II", len(text), JSON_CHUNK) + text)
            file.write(struct.pack("<II", length, BINARY_CHUNK) + b"".join(chunks))
