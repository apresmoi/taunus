"""Looks for parts that go through each other: standing still, and turning in every gear. Used by build.py --check."""
import itertools
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TOLERATED = 90.0      # cubic millimetres: press fits, splines drawn without play and faces that touch


def write(name, lines):
    (HERE / "checks").mkdir(exist_ok=True)
    (HERE / "checks" / name).write_text("\n".join(lines) + "\n")


def shared_room(bodies):
    """[(volume in mm3, part, part, box)] of all pairs that share more than 1 mm3, largest first."""
    boxes = {n: np.array(b.bounding_box()).reshape(2, 3) for n, b in bodies.items()}
    found = []
    for a, b in itertools.combinations(bodies, 2):
        if (boxes[a][0] > boxes[b][1]).any() or (boxes[b][0] > boxes[a][1]).any():
            continue
        shared = bodies[a] ^ bodies[b]
        if shared.volume() > 1:
            found.append((shared.volume(), a, b, np.array(shared.bounding_box()).reshape(2, 3)))
    return sorted(found, key=lambda f: -f[0])


def overlaps(parts):
    found = shared_room({p.node: p.body.simplify(.03).transform(np.asarray(p.place, float)) for p in parts})
    write("overlaps.txt", [f"{v:9.0f} mm3  {a} x {b}   from {box[0].round(0)} to {box[1].round(0)}" for v, a, b, box in found])
    big = [f for f in found if f[0] > TOLERATED]
    print(f"standing still: {len(found)} pairs of parts share some room, {len(big)} of them more than {TOLERATED:.0f} mm3")
    for v, a, b, _ in big:
        print(f"  {v:7.0f} mm3  {a} x {b}")


def turned(point, direction, angle):
    """A 3x4 matrix that turns right-handed about an axis, millimetres."""
    x, y, z = np.asarray(direction, float) / np.linalg.norm(direction)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    m = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * k @ k
    p = np.asarray(point, float) * 1000
    return np.c_[m, p - m @ p]


def motion(parts, motions, angles=(0, 17, 40, 95)):
    """Moves the parts as drivetrain.json says a website should, in every gear, and looks for teeth that clash."""
    turns, slides, axes, swings = motions["turns"], motions["slides"], motions["axes"], motions["swings"]
    joints = {n: j for n, j in motions["universal-joints"].items() if n != "how"}
    moving = {p.node: p for p in parts if p.node in turns or p.node in slides or p.node in joints or p.node in swings}
    still = {n: p.body.simplify(.03).transform(np.asarray(p.place, float)) for n, p in moving.items()}
    rest = {(a, b): v for v, a, b, _ in shared_room(still)}
    lines, worst = [], 0
    for gear in motions["gears"]:
        for crank in angles:
            now = {}
            for node, body in still.items():
                body = body.translate(tuple(np.array(slides.get(node, {}).get(gear, (0, 0, 0)), float) * 1000))
                if node in turns:
                    axis = axes[turns[node]["axis"]]
                    body = body.transform(turned(axis["point"], axis["direction"], np.radians(crank) * turns[node]["per_crank_turn"][gear]))
                if node in swings and gear in swings[node]["degrees"]:
                    body = body.transform(turned(swings[node]["point"], swings[node]["direction"], np.radians(swings[node]["degrees"][gear])))
                if node in joints:
                    shaft, joint = axes["propshaft"], joints[node]
                    x = turned((0, 0, 0), shaft["direction"], np.radians(crank) * turns["propshaft"]["per_crank_turn"][gear])[:, :3] @ joint["propshaft-fork"]
                    y = np.cross(-np.array(axes[joint["partner"]]["direction"]), x)
                    y /= np.linalg.norm(y)
                    body = moving[node].body.simplify(.03).transform(np.c_[x, y, np.cross(x, y), np.array(joint["centre"]) * 1000])
                now[node] = body
            for v, a, b, _ in shared_room(now):
                more = v - rest.get((a, b), 0)
                if more > 5:
                    worst = max(worst, more)
                    lines.append(f"gear {gear}, crankshaft at {crank:3d} degrees: {more:7.0f} mm3 more than at rest  {a} x {b}")
    write("motion.txt", lines or ["In every gear all teeth keep clear of each other."])
    print(f"turning: {len(motions['gears'])} gears at {len(angles)} crank angles, {len(lines)} clashes, the worst {worst:.0f} mm3")
    for line in lines[:14]:
        print("  " + line)
