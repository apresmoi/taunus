"""Tests the finished engine: volumes, weights, fits, valve timing, collisions over a full 720 degrees, and motion.mjs.

run(meshes) prints what it finds and returns it for engine.json.
"""
import json
import shutil
import subprocess

import fcl
import numpy as np
import trimesh

import bottom_end
import kinematics as K
import motion
import parts
import top_end
from shapes import rod
from sizes import HERE, S

TOUCH = .12  # mm; meshes are made of flat triangles, so surfaces that only touch overlap by about this much
EVERY = 2    # degrees between two positions
BY = {part.key: part for part in parts.PARTS}


def compression():
    bore, gap = S.cylinders.bore, S.piston.deck_clearance
    swept = np.pi / 4 * bore ** 2 * S.cylinders.stroke / 1000
    chamber = top_end.chamber_roof()[1]
    ring = np.pi / 4 * S.head_gasket.bore ** 2 * S.head_gasket.thickness / 1000
    crown, top = bottom_end.crown, bottom_end._top
    over = rod(bore / 2, (0, crown - 6, 0), (0, crown + gap, 0)).cut(bottom_end.piston()).Volume() / 1000
    beside = np.pi * (bore ** 2 / 4 - (bottom_end.radius - .35) ** 2) * (crown - top) / 1000  # the slit above the top ring
    over -= beside * 6 / (crown - top)  # what lies over the crown, its valve pockets included
    dead = chamber + ring + over
    ratio = lambda v: 1 + swept / v
    least = 63.7 + ring * 1.07 / 1.195 + over - np.pi / 4 * bore ** 2 * (gap - .079) / 1000
    most = 66.7 + ring * 1.32 / 1.195 + over + np.pi / 4 * bore ** 2 * (.521 - gap) / 1000
    result = {"displacement_cm3": round(swept * 4, 1), "chamber_cm3": round(chamber, 2), "gasket_cm3": round(ring, 2), "over_piston_cm3": round(over, 2),
              "compression_ratio": round(ratio(dead), 2), "ratio_with_slit_above_top_ring": round(ratio(dead + beside), 2),
              "ratio_within_the_manuals_tolerances": [round(ratio(most), 2), round(ratio(least), 2)],
              "chamber_needed_for_9.0_cm3": round(swept / 8 - ring - over, 1), "chamber_needed_for_8.4_cm3": round(swept / 7.4 - ring - over, 1)}
    return result


def closed(meshes):
    """Names of shapes whose surface has holes."""
    leaky = []
    for name, (points, faces, _) in meshes.items():
        solid = trimesh.Trimesh(points, faces)
        solid.merge_vertices(digits_vertex=4)
        if (np.bincount(solid.edges_unique_inverse) % 2).any():
            leaky.append(name)
    return leaky


def weights(meshes):
    volume = lambda name: trimesh.Trimesh(*meshes[name][:2], process=False).volume / 1000
    steel, light = S.engine.steel_density, S.engine.aluminium_density
    return {"connecting_rod_g": [round(steel * sum(volume(n) for n in ("connecting-rod", "rod-cap", "rod-bolts"))), S.connecting_rod.weight],
            "piston_g": [round(light * volume("piston")), S.piston.weight], "piston_pin_g": [round(steel * volume("piston-pin")), S.piston_pin.weight]}


def fits():
    """Running clearances of the model, on the diameter, next to the range the manual allows."""
    seat = top_end.SEAT
    table = {
        "crankshaft in main bearings": (2 * bottom_end.shell_inner - S.crankshaft.main_journal, .020, .066),
        "rods on crankpins": (S.main_bearings.clearance, .020, .066), "rods sideways": (S.connecting_rod.side_clearance, .089, .267), "crankshaft endways": (S.crankshaft.endplay, .10, .20),
        "pistons in bores": (S.cylinders.bore - S.piston.diameter, .036, .056), "pins in pistons": (S.piston.pin_clearance, .005, .010), "pins pressed into rods": (S.piston_pin.diameter - S.connecting_rod.small_bore, .02, .05),
        "rings in grooves": (S.piston.ring_clearance, .051, .101), "camshaft in bearings": (S.camshaft.bearing_bore - S.camshaft.journal, .03, .18), "auxiliary shaft in bearings": (S.auxiliary_shaft.bearing_bore - S.auxiliary_shaft.journal, .015, .065),
        "intake stems in guides": (S.head.guide_bore - 2 * seat["intake"].stem, .025, .069), "exhaust stems in guides": (S.head.guide_bore - 2 * seat["exhaust"].stem, .038, .081),
        "lash adjusters in head": (S.head.adjuster_bore - S.lash_adjuster.diameter, .018, .069), "lobes through camshaft bearings": (S.camshaft.bearing_bore - 2 * float(np.hypot(*K.lobe(1, "intake").T).max()), .1, 9),
        "spring shorter than coils allow": (S.valve_spring.shortest - top_end.spring_mesh()[3]["solid_height"], 0, 9)}
    return {name: [round(float(value), 4), low, high] for name, (value, low, high) in table.items()}


def timing(meshes):
    """Valve timing read back from the finished camshaft: its lobes are cut from the mesh and turned against the followers."""
    shaft, found = trimesh.Trimesh(*meshes["camshaft"][:2], process=False), {}
    for c in K.CYLINDERS:
        for kind in K.KINDS:
            cut = trimesh.intersections.mesh_plane(shaft, [0, 0, 1], [0, 0, K.valve_z(c, kind)])[:, :, :2]
            a, b = cut[:, 0], cut[:, 1]
            ball, tip, pad = K.follower(kind)
            up = K.valve_axis(kind)[1]

            def opened(angle):
                p, q = K.turn(a, angle / 2) + K.cam_axis, K.turn(b, angle / 2) + K.cam_axis
                way = q - p
                size = np.maximum((way ** 2).sum(1), 1e-12)

                def gap(turned):
                    centre = K.turn(pad, turned, ball)
                    t = np.clip(((centre - p) * way).sum(1) / size, 0, 1)
                    return np.hypot(*(p + t[:, None] * way - centre).T).min() - S.follower.pad_radius
                low, high = -.5, 12.0
                for _ in range(34):
                    middle = (low + high) / 2
                    low, high = (middle, high) if gap(K.SIDE[kind] * middle) < 0 else (low, middle)
                return float((tip - K.turn(tip, K.SIDE[kind] * high, ball)) @ up)

            peak = K.full_lift_at(c, kind)
            opens, closes = np.arange(peak - 146, peak - 126, .25), np.arange(peak + 122, peak + 142, .25)
            before, after = np.array([opened(x) for x in opens]), np.array([opened(x) for x in closes])
            start, end = np.interp(S.valves.opening_lift, before, opens), np.interp(-S.valves.closing_lift, -after, closes)
            top = K.fires_at(c)
            if kind == "intake":
                found[f"{kind}-{c}"] = [(top + 360 - start) % 720, (end - top - 540) % 720, opened(peak)]
            else:
                found[f"{kind}-{c}"] = [(top + 180 - start) % 720, (end - top - 360) % 720, opened(peak)]
    asked = {"intake": [S.valves.intake_opens, S.valves.intake_closes, S.valves.lift], "exhaust": [S.valves.exhaust_opens, S.valves.exhaust_closes, S.valves.lift]}
    result = {}
    for kind in K.KINDS:
        rows = np.array([found[f"{kind}-{c}"] for c in K.CYLINDERS])
        result[kind] = {"opens_deg": [round(rows[:, 0].min(), 1), round(rows[:, 0].max(), 1), asked[kind][0]], "closes_deg": [round(rows[:, 1].min(), 1), round(rows[:, 1].max(), 1), asked[kind][1]],
                        "lift_mm": [round(rows[:, 2].min(), 3), round(rows[:, 2].max(), 3), asked[kind][2]]}
    return result


class Bodies:
    """All parts as collision bodies that can be moved to any crank angle."""

    def __init__(self, meshes):
        self.meshes, self.shapes, self.trees = meshes, {}, {name: self.tree(points, faces) for name, (points, faces, _) in meshes.items()}
        self.bodies = {part.key: fcl.CollisionObject(self.trees[part.shape]) for part in parts.PARTS if part.shape != "valve-spring"}

    @staticmethod
    def tree(points, faces):
        tree = fcl.BVHModel()
        tree.beginModel(len(points), len(faces))
        tree.addSubModel(points, faces)
        tree.endModel()
        return tree

    def move(self, angle):
        for key, body in self.bodies.items():
            turn, at, _ = motion.placed(BY[key], angle)
            if key == "timing-belt":  # it bends as it runs
                points, faces, _ = self.meshes[key]
                body = self.bodies[key] = fcl.CollisionObject(self.tree(K.run_belt(points, angle), faces))
            body.setTransform(fcl.Transform(turn.as_matrix(), at))

    def points(self, key, angle):
        turn, at, stretch = motion.placed(BY[key], angle)
        points = self.meshes[BY[key].shape][0]
        return turn.apply((K.run_belt(points, angle) if key == "timing-belt" else points) * stretch) + at

    def solid(self, name, angle=0):
        if name == "timing-belt":
            points, faces, _ = self.meshes[name]
            return trimesh.Trimesh(K.run_belt(points, angle), faces, process=False)
        if name not in self.shapes:
            self.shapes[name] = trimesh.Trimesh(*self.meshes[name][:2], process=False)
        return self.shapes[name]

    def depth(self, one, other, angle):
        """How far the corners of either part reach into the other, in millimetres."""
        worst = 0.0
        for a, b in ((one, other), (other, one)):
            turn, at, _ = motion.placed(BY[b], angle)
            local = turn.inv().apply(self.points(a, angle) - at)
            solid = self.solid(BY[b].shape, angle)
            low, high = solid.bounds
            local = local[((local > low - .01) & (local < high + .01)).all(1)]
            if not len(local):
                continue
            # Inside only if rays in three directions agree, as corners that lie on a surface confuse a single ray.
            inside = np.ones(len(local), bool)
            for way in ((.913, .287, .291), (-.371, .871, .323), (.221, -.411, -.885)):
                here = np.flatnonzero(inside)
                if len(here):
                    hits = solid.ray.intersects_location(local[here], np.tile(way, (len(here), 1)), multiple_hits=True)[1]
                    inside[here] = np.bincount(hits, minlength=len(here)) % 2 == 1
            local = local[inside]
            if len(local) > 400:
                local = local[np.random.default_rng(0).choice(len(local), 400, replace=False)]
            if len(local):
                worst = max(worst, trimesh.proximity.closest_point_naive(solid, local)[1].max() if len(solid.faces) * len(local) < 4e6 else trimesh.proximity.closest_point(solid, local)[1].max())
        return float(worst)


def collisions(bodies):
    """Every pair of parts that comes closer than touching, at any crank angle."""
    objects = bodies.bodies
    touching, keys = {}, list(objects)
    group = {}
    for key in keys:  # parts that move as one never meet at another angle
        m = BY[key].motion or {}
        group[key] = json.dumps([m.get("move"), m.get("cylinder"), m.get("valve"), m.get("ratio")]) if m.get("move") != "follower" else key

    def bound(key, angle):
        p = bodies.points(key, angle)
        return p.min(0) - .05, p.max(0) + .05

    still = {key: bound(key, 0) for key in keys if not BY[key].motion}
    request = fcl.CollisionRequest()
    for angle in range(0, 720, EVERY):
        bodies.move(angle)
        limits = {key: still[key] if key in still else bound(key, angle) for key in keys}
        low, high = np.array([limits[k][0] for k in keys]), np.array([limits[k][1] for k in keys])
        for i, a in enumerate(keys):
            near = np.flatnonzero(((low[i] <= high) & (high[i] >= low)).all(1))
            for j in near[near > i]:
                b = keys[j]
                if angle and group[a] == group[b]:
                    continue
                if fcl.collide(objects[a], objects[b], request, fcl.CollisionResult()):
                    touching.setdefault((a, b), []).append(angle)
    worst = {}
    for (a, b), angles in touching.items():
        some = angles if len(angles) <= 6 else [angles[k] for k in np.linspace(0, len(angles) - 1, 6).astype(int)]
        depth, at = max((bodies.depth(a, b, angle), angle) for angle in some)
        worst[a, b] = (round(depth, 3), at, len(angles))
    return worst


def valve_to_piston(bodies):
    """Least distance between each valve and its piston while running, and with a broken belt: valve open, piston up."""
    result = {}
    for kind in K.KINDS:
        least = (np.inf, 0)
        for angle in range(0, 720, 2):
            bodies.move(angle)
            gap = fcl.distance(bodies.bodies[f"valve-{kind}-1"], bodies.bodies["piston-1"], fcl.DistanceRequest(), fcl.DistanceResult())
            least = min(least, (gap, angle))
        up = np.array([*K.valve_axis(kind)[1], 0])
        bodies.move(0)
        valve = bodies.bodies[f"valve-{kind}-1"]
        turn, at, _ = motion.placed(BY[f"valve-{kind}-1"], 0)
        valve.setTransform(fcl.Transform(turn.as_matrix(), at - S.valves.lift * up))
        broken = fcl.distance(valve, bodies.bodies["piston-1"], fcl.DistanceRequest(), fcl.DistanceResult())
        result[kind] = {"least_mm": round(float(least[0]), 2), "at_deg": least[1], "belt_broken_mm": round(float(broken), 2)}
    return result


def springs(bodies):
    """The springs change shape, so they are tried shut, half open and open."""
    worst = 0.0
    for kind in K.KINDS:
        for part in (f"valve-{kind}-1", f"valve-stem-seal-{kind}-1", f"cam-follower-{kind}-1", "cylinder-head"):
            peak = K.full_lift_at(1, kind)
            for angle in (peak, peak - 60, peak - 170):
                worst = max(worst, bodies.depth(f"valve-spring-{kind}-1", part, angle))
    return round(worst, 3)


def javascript(meshes):
    """motion.mjs, given only engine.json and the GLB, must put every part and every point of the belt where Python does."""
    if not shutil.which("node"):
        return None
    from scipy.spatial.transform import Rotation

    from build_engine import placed
    from place_engine import place
    origin, axes, *_ = place()
    angles, rest, (points, _, normals) = [0, 37, 111, 222.5, 360, 474, 590, 701], {}, meshes["timing-belt"]
    for part in parts.PARTS:
        turn, at, _ = placed(part, 0, origin, axes)
        rest[part.key] = {"translation": at.tolist(), "rotation": turn.as_quat().tolist()}
    script = ("import {place, beltRunner} from '../../../../web/src/viewer/car/motion.mjs'; import {readFileSync} from 'node:fs';"
              "const engine = JSON.parse(readFileSync('engine.json')), {rest, angles, points, normals} = JSON.parse(readFileSync(0));"
              "const run = beltRunner(engine, points, normals), p = new Float64Array(points.length), n = new Float64Array(points.length);"
              "console.log(JSON.stringify(angles.map((a) => { run(a, p, n);"
              "return {nodes: Object.fromEntries(Object.keys(rest).map((k) => [k, place(engine, k, rest[k], a)])), belt: [...p], length: Math.max(...n.map((v, i) => i % 3 ? 0 : Math.abs(Math.hypot(v, n[i + 1], n[i + 2]) - 1)))}; })));")
    given = json.dumps({"rest": rest, "angles": angles, "points": (points / 1000).ravel().tolist(), "normals": normals.ravel().tolist()})
    out = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], input=given, capture_output=True, text=True, cwd=HERE, check=True).stdout)
    far = 0.0
    for angle, row in zip(angles, out):
        for part in parts.PARTS:
            turn, at, stretch = placed(part, angle, origin, axes)
            js, corners = row["nodes"][part.key], np.eye(3) * .05
            there = Rotation.from_quat(js["rotation"]).apply(corners * js["scale"]) + js["translation"]
            far = max(far, np.abs(turn.apply(corners * stretch) + at - there).max())
        far = max(far, np.abs(np.reshape(row["belt"], (-1, 3)) - K.run_belt(points, angle) / 1000).max(), row["length"] / 1000)
    return round(far * 1000, 4)


def run(meshes):
    result = {"shapes_with_holes": closed(meshes), "volumes": compression(), "weights": weights(meshes), "clearances": fits(), "valve_timing": timing(meshes)}
    bodies = Bodies(meshes)
    result["valve_to_piston"] = valve_to_piston(bodies)
    pairs = collisions(bodies)
    bad = {pair: found for pair, found in pairs.items() if found[0] > TOUCH}
    result["collisions"] = {"positions_tried": 720 // EVERY, "pairs_that_touch": len(pairs) - len(bad), "deepest_touch_mm": max((f[0] for p, f in pairs.items() if p not in bad), default=0),
                            "springs_deepest_mm": springs(bodies), "pairs_that_collide": [[*pair, *found] for pair, found in sorted(bad.items(), key=lambda x: -x[1][0])]}
    for name, value in result.items():
        print(name, json.dumps(value, indent=1) if name != "collisions" else "")
    c = result["collisions"]
    print({k: v for k, v in c.items() if k != "pairs_that_collide"})
    for row in c["pairs_that_collide"]:
        print("  COLLIDES %-28s %-28s %.2f mm at %d deg, %d positions" % tuple(row))
    return result
