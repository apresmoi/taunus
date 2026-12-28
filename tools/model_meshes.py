"""Read the source meshes belonging to a published set of parts."""
import json

import trimesh


def meshes_of(root, keys, private=False):
    """Yield (group, node), mesh and placement. Keep unnamed children with the part they belong to."""
    sources = {}
    fitted = root / "fitted/fitted.json"
    if fitted.exists():
        for name, part in json.loads(fitted.read_text())["parts"].items():
            if (part["group"], name) in keys:
                sources.setdefault(fitted.with_suffix(".glb"), {})[name] = (part["group"], name)
    factory = root / "ford/as-built.json"
    if not private and factory.exists():
        for name, part in json.loads(factory.read_text())["parts"].items():
            key = part["group"], part["node"]
            if key in keys:
                sources.setdefault(root / "ford/ford.glb", {})[name] = key
    replaced = {key for names in sources.values() for key in names.values()}
    for group, node in sorted(set(keys) - replaced):
        folder = root.parent / "mine/own" if group == "own" else root / group
        sources.setdefault(folder / f"{group}.glb", {})[node] = (group, node)
    for file, names in sources.items():
        if not file.exists():
            file = next(file.parent.glob("*.glb"))
        scene = trimesh.load_scene(file, process=False)
        for child in sorted(scene.graph.nodes_geometry):
            node = child
            while node is not None and node not in names:
                node = scene.graph.transforms.parents.get(node)
            if node is not None:
                transform, geometry = scene.graph[child]
                yield names[node], scene.geometry[geometry], transform
