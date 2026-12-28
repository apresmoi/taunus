"""Changes below the glass line. Ford's common rear platform, spare well,
rails and filler stay where the measured car puts them [c 19,21,169].
"""
import importlib
import sys
from types import SimpleNamespace

from kit import (EARLY, GHIA, GHIAS, GT75, GXL, L74, L81, MEASURED, SALOONS, VERSIONS,
                 SP79, SP5, merge, Frame, Mesh, Part, body_mesh, box, join, loft, np, outline,
                 plate, rect, rod, slot, tube)


def press_tools():
    """Use the structure scripts' glass section and folded headlamp carrier.
    Keep the cabin's separate measurements and shape library intact."""
    names = ("sheet", "measurements", "part", "floor", "rails", "nose", "tail")
    old = {n: sys.modules.pop(n, None) for n in names}
    sys.path.insert(0, str(MEASURED.parent / "structure"))
    try:
        return SimpleNamespace(**{n: importlib.import_module(n) for n in names})
    finally:
        sys.path.pop(0)
        for n, value in old.items():
            if value is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = value


def shelf(end):
    # [m] Top of the trim in benches.shelf is 923..936, thickness 7.
    # [e] Raised beads underneath and folded front lip. [c 91 figs 13-15]
    place = Frame((0, 914, -1136), x=(1, 0, 0), y=(0, 13, -349))
    depth = end - 1136
    top = plate(outline([(-685, 0), (685, 0), (658, depth), (-658, depth)], 18), -2, 0)
    ribs = []
    for x in (-550, -355, -160, 0, 160, 355, 550):
        rib = slot((x, 46), (x, depth - 45), 18)
        ribs.append(plate(rib, -9, -1, 1, 5) - plate(rib.offset(-2), -7, 1, 0, 3))
        top -= plate(rib.offset(-2), -4, 2)
    return place.put(join(top, *ribs, box(-640, 640, 1, 3, -24, 0),
                          box(-650, 650, depth-3, depth-1, -14, 0)))


def quarter(end):
    # [b] Keep the rear door aperture clear. The cheek on the parcel shelf
    # ends at x=677. [m] Arch crown 665 at z=-1289. [e] Access aperture,
    # return flanges, swage and hinge pad under the boot reveal.
    place = Frame((681, 0, 0), x=(0, 0, -1), y=(0, 1, 0))
    q = outline([(1160, 646), (1230, 661), (1289, 665), (1350, 661), (1410, 645), (1500, 611),
                 (1570, 562), (1680, 562), (end+65, 869), (end, 920),
                 (1190, 910)], 14)
    hole = rect(1260, 1460, 712, 846, 35)
    rim = plate(hole.offset(7) - hole, 0, 8, 2)
    side = plate(q - hole, 0, 1.5)
    pad = plate(rect(end-120, end, 860, 910, 8), -3, 2)
    for z in (end-95, end-25):
        pad += rod((z, 884, -11), (z, 884, 1), 9, 16)
        drill = rod((z, 884, -14), (z, 884, 8), 4.5, 16)
        pad -= drill
        side -= drill
    flange = rod((1192, 908, 0), (end, 918, 0), 5, 12)
    return place.put(join(side, pad, rim, flange))


def floor_side():
    """From the edge of the floor to the wheel house, which the seat and its trim hide from above."""
    # [m] The floor's lower side at x 560. [b] The wheel house begins at x 575 and is a circle of 375 about y 290, z -1289.
    edge = [(-800, 258), (-840, 262), (-880, 280), (-920, 322), (-960, 372), (-1000, 436), (-1040, 463), (-1080, 490),
            (-1120, 506), (-1160, 512), (-1690, 512)]
    beside = loft([[(545, y + 2, z), (578, y + 2, z), (578, y + 4, z), (545, y + 4, z)] for z, y in edge])
    # In front of the wheel it closes the foot of the house, as far as the sill.
    foot = [(-800, 260), (-898, 260), (-909, 263), (-915, 272), (-914, 300), (-917, 345)]
    ahead = loft([[(570, y, z), (762, y, z), (762, y + 2, z + 2), (570, y + 2, z + 2)] for z, y in foot])
    return merge(beside, ahead)


def shelf_end():
    """Goes on from the board behind the backrest to the inner quarter, and stands on the wheel house."""
    # [m] The board leans from z -1130 at y 524 to -1231 at 924. [b] The house begins at x 575 and is 656 high there.
    place = Frame((0, 524, -1130), x=(1, 0, 0), y=(0, 400, -101))
    side = outline([(460, -8), (577, -8), (577, 132), (684, 132), (684, 400), (460, 400)], 8)
    field = rect(520, 652, 180, 370, 24)
    return place.put(join(plate(side - field, 0, 1.5), plate(field.offset(1) - field.offset(-6), 0, 6, 1), plate(field.offset(-5), 4.5, 6)))


def spare(version):
    # [c 163–164] Use the road wheel's pressing, without studs or hubcap.
    # [m] Rotate its axis from +X to +Y, centring on the spare clamp.
    car = version.split("/")[0]
    node = "wheel-rear-left" + ("-sp" if version == SP79 else "")
    if version in (L74, L81):
        # The body draws just the exposed centre on top of a common barrel.
        barrel = body_mesh(car, node, materials=("alloy-dark",))
        centre = body_mesh(car, "steel-wheel-rear-left")
        rim = Mesh(np.vstack([barrel.points, centre.points]),
                   np.vstack([barrel.faces, centre.faces + len(barrel.points)]))
    else:
        rim = body_mesh(car, node)
    return Mesh(rim.points - [735, 280, -1289], rim.faces).moved(
        [[0, -1, 0], [1, 0, 0], [0, 0, 1]], (179, 424, -1796))


def measured(group, keys):
    """Copy only the named pressings, keeping all disconnected primitives."""
    import json
    import trimesh
    folder = MEASURED.parent / group
    meta = json.loads((folder / (group + ".json")).read_text())["parts"]
    scene = trimesh.load_scene(folder / (group + ".glb"), process=False)
    for key in keys:
        chunks = []
        for n in scene.graph.nodes_geometry:
            parent = n
            while parent in scene.graph.transforms.parents and parent != key:
                parent = scene.graph.transforms.parents[parent]
            if parent == key:
                pose, geom = scene.graph[n]
                m = scene.geometry[geom]
                chunks.append(Mesh(trimesh.transform_points(m.vertices, pose) * 1000, m.faces))
        yield key, meta[key], merge(*chunks)


def adapted(key, meta, mesh, group, versions, finish, source):
    return Part(key + "-" + versions[0][:4], versions, meta["name"], meta["es"],
                Mesh(mesh.points, mesh.faces), finish, source=source, group=group,
                catalogue=[(r["page"], r["fig"]) for r in meta["catalogue"]],
                id=meta["id"], explode=tuple(meta["explode"]))


def longer_boot():
    # [b] The Ghia rear panel and boot opening both end 78 mm further
    # back. Lengthen only the strip behind the well and drains [m].
    versions = (L81, GHIA, GHIAS)
    z = lambda v: body_mesh(v.split("/")[0], "boot-frame").points[:, 2].min()
    extra = round(z(SP5) - z(GHIA))
    keys = ("floor-boot", "floor-boot-left", "floor-boot-right", "rear-beam",
            "rear-rail-extension-left", "rear-rail-extension-right", "rear-bumper-arms")
    for key, info, mesh in measured("structure", keys):
        depth = -mesh.points[:, 2]
        if key.startswith("floor-boot"):
            weight = np.clip((depth - 2159) / 12, 0, 1)
        elif key == "rear-beam":
            weight = 1.
        else:
            # [m] Leave the bumper bolts at 2050 and 2130 in the rails.
            weight = np.clip((depth - 2140) / 28, 0, 1)
        mesh.points[:, 2] -= extra * weight
        yield adapted(key, info, mesh, "structure", versions, "black painted steel",
                      "Measured pressing extended behind the spare to the Ghia boot frame. Bolt centres unchanged.")
    for key, info, mesh in measured("wiring", ("loom-tail", "loom-number-plate", "loom-rear-window", "loom-sill")):
        x, y, zed = mesh.points.T
        if key == "loom-rear-window":
            # [b] Locate the heated contacts just inside each edge of the glass.
            glass = body_mesh(GHIA.split("/")[0], "rear-window", materials=("glass",)).points
            for side, tip in ((1, -1493), (-1, -1461)):
                edge = glass[np.argmin((glass[:, 1]-1104)**2 + (glass[:, 0]-side*600)**2)]
                region = (side*x > 0) & (zed < -1100)
                zed[region] += (edge[2] - tip) * np.clip((y[region]-820) / 250, 0, 1)
        else:
            zed -= extra * np.clip((-zed - 1900) / 175, 0, 1)
        yield adapted(key, info, mesh, "wiring", (GHIA, GHIAS) if key == "loom-rear-window" else versions, "black rubber",
                      "Measured harness routed to Ghia rear skirt and heated window. Hidden slack estimated.")


def fillers():
    # [m] Keep the tank, clamps and hole in the right-hand platform.
    # [b] Depth changes only at the upper bend. Cap outline [e] after
    # fig.14, p.169, including the earlier 74BR-9030-B.
    for key, meta, original in measured("systems", ("fuel-filler-neck", "fuel-cap", "fuel-filler-seal")):
        for versions in ((L74, GXL), (GT75, SP79), (L81, GHIA, GHIAS)):
            def inset(v):
                flap = body_mesh(v.split("/")[0], "fuel-flap").points
                return np.median(flap[:, 0])
            shift = inset(versions[0]) - inset(SP5)
            mesh = Mesh(original.points.copy(), original.faces)
            if key == "fuel-filler-neck":
                shift *= np.clip((mesh.points[:, 1] - 665) / 34, 0, 1)
            mesh.points[:, 0] += shift
            material = {"fuel-cap": "black plastic", "fuel-filler-neck": "steel", "fuel-filler-seal": "black rubber"}[key]
            yield adapted(key, meta, mesh, "systems", versions, material,
                          "Measured tank and neck through the boot floor, upper end set back behind this body's flap.")


def drains(p):
    # [c 63 fig.23] Shorter front doors, separate rear doors. [b] Use
    # only the straight lower seam, ahead of the rear wheel arch.
    for versions in ((L74, GXL), (L81, GHIA, GHIAS)):
        for rear, node in ((False, "driver-door"), (True, "rear-door-left")):
            base = body_mesh(versions[0].split("/")[0], node).points
            z = base[base[:, 1] < 340, 2]
            positions = np.linspace(z.min()+85, z.max()-85, 2 if rear else 3)
            p.measurements.DOOR_DRAIN_Z = [(a+30, a-30) for a in positions]
            flaps = p.tail.door_drains().translate((12, 0, 0))
            for left, side, es in ((True, "left", "izquierda"), (False, "right", "derecha")):
                door = node if left else "rear-door-right" if rear else "passenger-door"
                yield Part(f"door-drains-{door}-{versions[0][:4]}", versions,
                           ("Rear" if rear else "Front") + " door drains, " + side,
                           "Desagües de puerta " + ("trasera " if rear else "delantera ") + es,
                           flaps if left else flaps.mirror((1, 0, 0)), "black rubber",
                           source="Catalogue p.63, spaced along the lower edge of the saloon door.",
                           catalogue=[(63, 23)], group="structure", id="door-drains", door=door)


def courtesy_wiring():
    # [m] wiring/measurements.py, clipped at the switch branch. The
    # aftermarket speaker leads do not belong to the production looms.
    for side, name, es in ((1, "driver", "izquierda"), (-1, "passenger", "derecha")):
        path = [(570, 727, 698), (590, 740, 703), (612, 746, 704), (650, 746, 706),
                (674, 728, 709), (685, 706, 708), (687, 670, 703), (688, 640, 700),
                (696, 620, 697), (714, 606, 695), (730, 602, 690), (737, 602, 683)]
        plug = box(732, 744, 597, 607, 672, 682, 1.5)
        yield Part("loom-door-" + name + "-switch", VERSIONS,
                   "Courtesy light switch lead, " + name + " side", "Ramal de interruptor de puerta " + es,
                   {"black rubber": tube(np.asarray(path) * [side, 1, 1], 4),
                    "black plastic": plug if side == 1 else plug.mirror((1, 0, 0))},
                   source="Measured pillar switch leads without speaker branches.",
                   catalogue=[(196, 25), (196, 26)], group="wiring", id="wiring")
    # [m] The front light is common. Only the late coupe also has a rear lamp.
    for _, _, harness in measured("wiring", ("loom-roof-lamps",)):
        faces = harness.faces[(harness.points[harness.faces, 2] > 0).all(axis=1)]
        i, inv = np.unique(faces, return_inverse=True)
        yield Part("loom-roof-lamps-front", EARLY + (L81, GHIA, GHIAS),
                   "Front interior lamp lead", "Ramal de luz interior delantera",
                   Mesh(harness.points[i], inv.reshape(-1, 3)), "black rubber",
                   source="Measured front branch up the windscreen pillar to the common lamp.",
                   catalogue=[(197, 43), (197, 26)], group="wiring", id="wiring")


def parts():
    p = press_tools()
    yield from longer_boot()
    yield from fillers()
    yield from drains(p)
    yield from courtesy_wiring()
    # [c 24] Early rectangular openings. [b] Headlamp outer edges 452..701
    # and y=559..715 on both early bodies. Retain measured radiator tabs.
    p.measurements.LAMP_PANEL = (393, 722, 540, 727)
    p.measurements.LAMP_OPENING = (459, 694, 565, 709, 12)
    lamp = p.nose.lamp_panel()
    for side, label, es in ((1, "left", "izquierdo"), (-1, "right", "derecho")):
        yield Part("radiator-support-" + label + "-early", EARLY,
                   "Headlamp panel and radiator upright, " + label, "Soporte de radiador " + es,
                   lamp if side == 1 else lamp.mirror((1, 0, 0)), "black painted steel",
                   source="P74BR-F002K83-D, catalogue pp.24,26. Headlamp opening sized to early body.",
                   catalogue=[(24, 4)], id="radiator-support", group="structure")

    for versions in ((L74, GXL), (L81, GHIA, GHIAS)):
        car = versions[0].split("/")[0]
        year = car[:4]
        rear = body_mesh(car, "rear-window", materials=("glass",))
        end = round(-rear.points[:, 2].min()) - 10   # [b] fold below the lower seal
        for node, name, es, page in (("rear-window", "Rear window seal", "Burlete de luneta", 91),
                                      ("windscreen", "Windscreen seal", "Burlete de parabrisas", 43)):
            p.tail.BODY = MEASURED.parents[2] / car / "models/body/saloon.glb"
            yield Part(node + "-seal-" + year, versions, name, es, p.tail.window_seal(node),
                       "black rubber", source="Twin-lip section of the measured seal along the saloon glass.",
                       catalogue=[(page, 2)], id="window-seals", group="structure")
        source = "Catalogue p.91. Saloon rear glass, wheel houses and parcel shelf trim determine the outline. Pressings estimated."
        yield Part("parcel-shelf-" + year, versions, "Parcel shelf panel", "Panel portapaquetes",
                   shelf(end), "black painted steel", source=source, catalogue=[(91, 13)],
                   id="parcel-shelf", group="structure")
        panel = quarter(end)
        for sign, side, es in ((1, "left", "izquierdo"), (-1, "right", "derecho")):
            yield Part("quarter-inner-panel-" + side + "-" + year, versions,
                       "Inner quarter and boot hinge support, " + side, "Panel interior trasero " + es,
                       panel if sign == 1 else panel.mirror((1, 0, 0)), "black painted steel",
                       source=source, catalogue=[(91, 14), (91, 15)], id="quarter-inner-panel", group="structure")
    side, shelf_side = floor_side(), shelf_end()
    for sign, label, es in ((1, "left", "izquierdo"), (-1, "right", "derecho")):
        yield Part("floor-side-" + label, SALOONS, "Side of the rear floor, " + label, "Costado del piso trasero, " + es,
                   side if sign == 1 else side.mirrored(), "black painted steel", id="floor-side", group="structure",
                   source="Between the measured edge of the floor and the wheel house of the body. Pressing estimated.")
        yield Part("parcel-shelf-end-" + label + "-saloon", SALOONS, "End of the parcel shelf, " + label, "Extremo de panel portapaquetes, " + es,
                   shelf_side if sign == 1 else shelf_side.mirror((1, 0, 0)), "black painted steel", id="parcel-shelf-end", group="structure",
                   catalogue=[(91, 14)], source="In line with the measured board behind the backrest, down to the wheel house of the body. Pressing estimated.")
    for version, versions, finish in ((L74, (L74,), "steel"), (L81, (L81,), "steel"),
                                      (GT75, (GXL, GT75), "steel"), (SP79, (SP79,), "chromed metal")):
        yield Part("spare-wheel-" + version.replace("/", "-"), versions, "Spare wheel", "Llanta de auxilio",
                   spare(version), finish, source="Catalogue p.164. Body's 13 inch wheel in the measured spare well.",
                   catalogue=[(163, 1)], id="spare-wheel", group="structure")
