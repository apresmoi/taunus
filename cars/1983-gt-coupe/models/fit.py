"""Finds the parts of different groups that run into each other, with the whole car at rest.

Usage: ~/.venvs/taunus-structure/bin/python cars/1983-gt-coupe/models/fit.py [folder] [--least 3] [--all]

  folder   where the groups lie, to look at another state than the one beside this script
  --least  how much two parts may overlap without being listed, in millimetres
  --all    lists the pairs that belong together as well

In front of a pair stands how far one of the two would have to move until they are clear of each other in that place, and
"through" if 40 mm are not enough, as for a cable in a panel. Behind it come the middle and the size of the place in the
car's frame, in millimetres. A pair that meets in several places is listed with the deepest one.

Pairs that belong together, like a hose and its stub, are in MEANT. They are only listed when they overlap by more than
they should, or when they do not meet at all any more.

It does not find a part that lies wholly inside another one. For two parts of the same group there is the group's own check.
Needs numpy, scipy, trimesh and embreex, half a minute and 0.8 GB.
"""
import argparse
import itertools
import re
from pathlib import Path

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector

here = Path(__file__).resolve().parent
GROUPS = ("body", "engine", "accessories", "drivetrain", "front", "systems", "inside", "wiring", "structure")
# Simple parts that another group has in detail, so the website hides them (STAND_INS in tools/models.py)
STAND_INS = r"engine/(crankshaft-pulley|pulley-bolt|distributor|oil-filter)|body/boot-well"
THROUGH = np.inf
# Pairs that belong together: one part, the other, the most they may overlap in millimetres, and why they do
MEANT = [
    # engine
    ("accessories/(exhaust-flange|intake-manifold)-bolts", "engine/cylinder-head", 30, "bolts in the head"),
    ("accessories/(pump-bracket|ac-compressor-bracket-rear|oil-pressure-gauge)", "engine/cylinder-head", 20, "screwed into the head"),
    ("accessories/(water-pump|fuel-pump|oil-separator|temperature-gauge|distributor-clamp|(alternator|ac-compressor)-bracket|battery-cable-negative)", "engine/cylinder-block", 20, "screwed or pushed into the block"),
    ("accessories/ac-compressor-bracket", "engine/head-gasket", 8, "lies against the edge of the gasket"),
    ("accessories/crankshaft-pulley", "engine/crankshaft", 30, "pushed onto the crankshaft"),
    ("accessories/distributor-housing", "engine/distributor-gear", 27, "the gear sits on the distributor's shaft"),
    ("accessories/spark-plug-lead-.", "engine/spark-plug-.", 18, "pushed onto the plugs"),
    ("accessories/pump-bracket", "front/steering-pump-arm", 20, "the steering pump swings on the bracket's bolt"),
    ("accessories/water-pump-(shaft|pulley)", "systems/fan-spacer", 15, "the fan's screws go through the spacer and the pulley into the pump's hub"),
    ("accessories/(water-pump|intake-manifold-fittings|fuel-hose)", "systems/(radiator-hose-lower|brake-vacuum-hose|fuel-filter)", 12, "hoses on their stubs"),
    ("accessories/throttle-cable", "systems/accelerator-cable", 12, "one cable, drawn in two halves"),
    ("accessories/exhaust-headers", "systems/exhaust-front-flange", 30, "the flange sits on the end of the headers"),
    # gearbox, driveshaft and axle
    ("drivetrain/clutch-pressure-plate", "engine/flywheel", 30, "screwed to the flywheel"),
    ("drivetrain/input-shaft", "engine/pilot-bearing", 20, "turns in the bearing"),
    ("drivetrain/gear-lever", "inside/gear-lever-boot", THROUGH, "comes up through the boot"),
    ("drivetrain/gearbox-crossmember", "structure/gearbox-mount-brackets", 8, "screwed together"),
    ("drivetrain/handbrake-lever", "structure/(gearbox-tunnel|floor-crossmember-front)", 15, "screwed to it"),
    ("drivetrain/handbrake-cable", "structure/(floor-rear-seat|handbrake-cable-guides)", 30, "its rubber sits in the step of the floor, and it runs in the guides"),
    ("drivetrain/rear-axle-(cover|housing)", "systems/brake-pipe-axle-cross", 20, "the pipe's clip is held by one of the cover's screws"),
    ("body/wheel.*", "front/front-wheel-studs-.*", 10, "the studs go through"),
    # what is screwed to the bodywork or goes through it: its holes are not drawn everywhere
    ("structure/(bulkhead|dashboard-crossmember)", "systems/(brake-servo-bracket|pedal-bracket|accelerator-lever)", 20, "screwed to it"),
    ("structure/bulkhead", "inside/speedometer-cable", 30, "in a rubber grommet"),
    ("structure/inner-wing-right", "systems/brake-pipe-front-right", 10, "in a rubber grommet"),
    ("structure/(rear-rail-extension-left|floor-front-left|exhaust-hanger-plate)", "systems/exhaust-(middle|rear)-hanger", 15, "screwed to it"),
    ("body/cowl|body/wiper-(left|right)", "systems/(wiper-pivot|washer-(jet|hose)).*", THROUGH, "come up through the cowl"),
    ("body/exhaust-tip", "systems/exhaust-rear-silencer", THROUGH, "pushed over the silencer's pipe"),
    ("body/(front|rear)-panel", "structure/((front|rear)-bumper-arms|rear-rail-extension-left)", THROUGH, "the bumpers' arms and the tow eye go through the panels"),
    ("body/(front|rear)-bumper", "structure/front-bumper-arms|inside/number-plate-lamp-(left|right)", 45, "screwed to the bumpers"),
    ("body/(sill|door-frame)-(left|right)", "structure/(sill-(inner|step)|door-drains)-(left|right)", 20, "welded together, and the drains' rubbers sit in it"),
    ("body/engine-bay-edges", "structure/radiator-support-top", 8, "welded together"),
    # doors, glass and seals
    ("body/(driver|passenger)-door", "inside/(door-(hinge|latch|striker|rail|switch)|window-(winder|channels)).*", THROUGH, "screwed into the door, or shut into it"),
    ("body/(driver|passenger)-door-window", "inside/(window-channels|door-rail)-.*", 25, "the glass runs in them"),
    ("body/door-frame-(left|right)", "inside/(door-(hinge|switch)|rear-side-(rail|trim)|seat-belt-front).*", 30, "screwed to the pillars"),
    ("body/(door-frame|sill|driver-door|passenger-door).*|structure/sill-(inner|step)-.*", "inside/door-seal-(left|right)", 45, "rubber, drawn as if nothing pressed on it"),
    ("body/boot-(frame|lid)", "inside/boot-seal", 45, "rubber, drawn as if nothing pressed on it"),
    ("body/(roof|cowl|boot-frame|rear-fender-(left|right)|rear-side-window-(left|right))", "structure/(windscreen|rear-window|rear-side-window)-seal.*", 30, "the rubber grips the glass and the edge of the sheet"),
    ("body/rear-fender-right", "systems/fuel-filler-seal", 10, "the rubber grips the edge of the sheet"),
    # wiring
    ("wiring/(loom-(bulkhead|engine-bay-driver)|added-cables-coil)", "structure/bulkhead", 30, "in a rubber grommet"),
    ("wiring/loom-(lamps-(left|right)|engine-bay-driver)", "structure/(inner-wing-left|radiator-support-(left|right))", 45, "through a hole that is not drawn"),
    ("wiring/loom-tank-sender", "structure/floor-boot", 8, "in a rubber grommet"),
    ("wiring/loom-door-(driver|passenger)", "body/((driver|passenger)-door|door-frame-(left|right))", THROUGH, "in rubber grommets, between door and pillar in a sleeve"),
    ("wiring/loom-(roof-lamps|rear-window|number-plate)", "body/(roof|rear-fender-(left|right)|rear-panel)|structure/rear-window-seal", 35, "behind the trim, through holes that are not drawn"),
    ("wiring/loom-console", "inside/console", THROUGH, "comes through the console to its gauges and switches"),
    ("wiring/.*", "accessories/(headlamp-relay-terminals|voltage-regulator|starter-solenoid-cap|ac-pressure-switch|battery-(clamp-positive|cable-negative)|fuse-box-splash-cover)", 15, "its plug or eye sits on it"),
    ("wiring/.*", "inside/(oil-pressure-gauge|ac-control-box|light-wiper-stalks|interior-lamp-front|horn-relay|door-speaker-left)|systems/washer-pump", 20, "its plug sits on it"),
    ("wiring/earth-engine-strap", "drivetrain/bell-housing|structure/bulkhead", 8, "screwed to it"),
]
REACH = 25  # places nearer to each other than this, in millimetres, count as one
STEPS = (3, 5, 8, 12, 18, 27, 40)
WAYS = np.array([way for way in itertools.product((-1, 0, 1), repeat=3) if any(way)], float)
WAYS /= np.linalg.norm(WAYS, axis=1, keepdims=True)


def load(folder):
    """The points in millimetres and the triangles of each part. Nodes that differ only by a number at the end are one part."""
    parts = {}
    for group in GROUPS:
        scene = trimesh.load(next((Path(folder) / group).glob("*.glb")), process=False)
        for node in scene.graph.nodes_geometry:
            place, key = scene.graph[node]
            name = f"{group}/{re.sub(r'_[0-9]+$', '', node)}"
            if re.fullmatch(STAND_INS, name):
                continue
            points, faces = parts.get(name, (np.zeros((0, 3)), np.zeros((0, 3), int)))
            parts[name] = np.vstack([points, trimesh.transform_points(scene.geometry[key].vertices, place) * 1000]), np.vstack([faces, scene.geometry[key].faces + len(points)])
    for name, (points, faces) in parts.items():
        _, first, index = np.unique(np.round(points * 500).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        faces = index.reshape(-1)[faces]
        parts[name] = points[first], faces[(faces != np.roll(faces, 1, axis=1)).all(1)]
    return parts


def rays_at(points, faces):
    return RayMeshIntersector(trimesh.Trimesh(points, faces, process=False))


def edges(points, faces):
    """Start, direction and length of every edge."""
    pairs = np.unique(np.sort(np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    start, way = points[pairs[:, 0]], points[pairs[:, 1]] - points[pairs[:, 0]]
    long = np.linalg.norm(way, axis=1)
    there = long > .001
    return start[there], way[there] / long[there, None], long[there]


def pierced(rays, start, way, long, every=False):
    """Where edges go through a surface, and through which of its triangles."""
    spots, edge, face = rays.intersects_location(start, way, multiple_hits=every)
    if not len(spots):
        return np.zeros((0, 3)), face
    far = np.einsum("ij,ij->i", spots - start[edge], way[edge])
    inside = (far > .01) & (far < long[edge] - .01)
    return spots[inside], face[inside]


def within(start, way, long, low, high):
    end = start + way * long[:, None]
    return ((np.minimum(start, end) < high) & (np.maximum(start, end) > low)).all(1)


def crossings(parts):
    """For every pair of parts of different groups that cross: the points where edges of one go through the other."""
    found = {}
    for group in sorted({name.split("/")[0] for name in parts}):
        names = [name for name in parts if name.startswith(group + "/")]
        count = np.cumsum([0] + [len(parts[name][0]) for name in names])
        rays = rays_at(np.vstack([parts[name][0] for name in names]), np.vstack([parts[name][1] + n for name, n in zip(names, count)]))
        owner = np.repeat(np.arange(len(names)), [len(parts[name][1]) for name in names])
        low, high = (np.array([f(parts[name][0], axis=0) for name in names]) for f in (np.min, np.max))
        for other, (points, faces) in parts.items():
            box = ((low < points.max(0)) & (high > points.min(0))).all(1)
            if other.startswith(group + "/") or not box.any():
                continue
            lines = edges(points, faces)
            near = within(*lines, low[box].min(0), high[box].max(0))
            spots, face = pierced(rays, *(x[near] for x in lines), every=True)
            for k in np.unique(owner[face]):
                found.setdefault(tuple(sorted((other, names[k]))), []).append(spots[owner[face] == k])
    return {pair: np.vstack(spots) for pair, spots in found.items()}


def places(spots):
    """The points of a pair, apart by place."""
    links = cKDTree(spots).query_pairs(REACH, output_type="ndarray")
    count, place = connected_components(coo_matrix((np.ones(len(links)), links.T), shape=(len(spots),) * 2), directed=False)
    return [spots[place == k] for k in range(count)]


def around(part, low, high):
    points, faces = part
    corners = points[faces]
    used, index = np.unique(faces[((corners.min(1) < high) & (corners.max(1) > low)).all(1)], return_inverse=True)
    return points[used], index.reshape(-1, 3)


def way_out(one, other, spots):
    """How far one of two parts would have to move until they are clear of each other in this place."""
    low, high = spots.min(0) - 45, spots.max(0) + 45
    one, other = around(one, low, high), around(other, low, high)
    sides = (rays_at(*other), edges(*one), 1), (rays_at(*one), edges(*other), -1)

    def meet(move):
        for rays, (start, way, long), sign in sides:
            start = start + sign * move
            near = within(start, way, long, low - 3, high + 3)
            hits = pierced(rays, start[near], way[near], long[near])[0] + (move if sign < 0 else 0)
            if ((hits > low) & (hits < high)).all(1).any():
                return True
        return False

    last = 0
    for far in STEPS:
        for way in WAYS:
            if not meet(way * far):
                near = last
                for _ in range(3):
                    middle = (near + far) / 2
                    near, far = (middle, far) if meet(way * middle) else (near, middle)
                return far
        last = far
    return THROUGH


def reason(pair):
    """How deep the two may overlap, why, and which line of MEANT says so."""
    for line, (one, other, most, why) in enumerate(MEANT):
        if any(re.fullmatch(one, a) and re.fullmatch(other, b) for a, b in (pair, pair[::-1])):
            return most, why, line
    return 0, "", None


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("folder", nargs="?", default=here)
    options.add_argument("--least", type=float, default=3)
    options.add_argument("--all", action="store_true")
    options = options.parse_args()
    parts = load(options.folder)
    pairs, used = [], set()
    for pair, spots in crossings(parts).items():
        deep, place = max(((way_out(parts[pair[0]], parts[pair[1]], place), place) for place in places(spots)), key=lambda x: x[0])
        most, why, line = reason(pair)
        used.add(line)
        if deep > options.least:
            pairs.append((deep, pair, place, deep <= most, f"{why}, {most} mm at most" if deep > most > 0 else why))
    strange = [pair for pair in pairs if not pair[3]]
    print(f"{len(parts)} parts. {len(pairs)} pairs overlap by more than {options.least:g} mm: {len(pairs) - len(strange)} belong together, {len(strange)} do not.\n")
    for deep, (one, other), place, meant, why in sorted(pairs if options.all else strange, key=lambda pair: (pair[3], -pair[0], pair[1])):
        middle, size = (place.min(0) + place.max(0)) / 2, np.ptp(place, axis=0)
        print(f"{'through' if deep == THROUGH else f'{deep:4.1f} mm'}  {one:40} {other:40} at {'{:.0f}, {:.0f}, {:.0f}'.format(*middle):18} {'{:.0f} x {:.0f} x {:.0f}'.format(*size):18} {why}")
    for line, (one, other, *_, why) in enumerate(MEANT):
        if line not in used:
            print(f"These should meet, but do not: {one} and {other} ({why})")
