# 3D models of the car

Each folder holds one group of parts, built to true size by scripts, so that a corrected measurement only means running them again.

| Folder | What | Made with |
| --- | --- | --- |
| `body/` | bodywork, doors, glass, lamps, bumpers | Blender |
| `engine/` | the engine, inside and out | CadQuery |
| `front/` | front suspension, steering, front brakes, wheels | CadQuery or Blender |
| `drivetrain/` | clutch, gearbox, driveshaft, rear axle and its suspension, rear brakes | CadQuery or Blender |
| `systems/` | exhaust, fuel tank and lines, brake hydraulics, handbrake, pedals, radiator and hoses, heater, wipers | CadQuery or Blender |
| `accessories/` | what is bolted to the engine or wired up around it: carburettor, air filter, ignition, starter, alternator, belts, air conditioning, battery, fuses | generated shapes, CadQuery or Blender |
| `inside/` | dashboard, instruments, switches, relays, seats, belts, door mechanisms | CadQuery or Blender |
| `structure/` | floor, rails, bulkhead, inner wings, spare wheel | CadQuery or Blender |
| `ford/` | what Ford fitted where this car has something else, for the comparison on the website. `change` in its json is the `id` of the difference in `cars/1983-gt-coupe/mine/alignment/original.json` | CadQuery or Blender |
| `wiring/` | wiring looms, plugs, earth points. The circuits are in `cars/1983-gt-coupe/circuits` | CadQuery or Blender |

## Ford equipment and the owner's car

`ford/as-built.json` describes the public car. Each entry in `omit` matches a full `group/node` with shell wildcards.
Each key in `parts` names a mesh in `ford/ford.glb`. Its `group` and `node` give its place in the public model.
The remaining fields describe it like any other part. Use a `material` already in the car, since the comparison file
colours every part blue. A moving replacement can name the old node in `hinge` to inherit its opening movement.

Keep the source groups intact. The owner's copy takes those groups as they are and keeps the blue shapes and
`ford.json` descriptions for comparison. The public car keeps the head flanges, gasket and bolts and the exhaust
joint ahead of the axle. The new silencers include their pipes and hangers. The coupling includes the gearbox hub.
The console socket and charger share a mesh that fills a hole in the panel.

## The car's frame

Metres. **+X is the driver's side** (the car's left), **+Y is up, +Z is forward**. The origin is on the road, midway between the four wheels. `body/measurements.py` defines it and holds the measured places of the wheels.

`frame.py` converts to and from the photographic scan (`scan/` in the website's private folder) and the whole-car photo cameras (its `photos/cameras.json`).

`photos.py` measures in the owner's photos: it shows parts of them with a pixel ruler, and tells where in the car a spot lies that two or more photos show. It uses the better cameras in `cameras.json` for the photos from underneath.

`fit.py` finds parts of different groups that run into each other. Run it whenever a group has changed. What is meant to overlap, like a bolt in its hole, stands in it with the reason.

The old source notes in the published drivetrain call this car's `shop` folder `docs/shop`.

## Files

`<folder>/<folder>.glb`: one named node per part, in metres in the car's frame, so it needs no placing. One plain material per part, no textures and no gloss: the website gives each material its real look by its name (`web/src/viewer/look/finishes.ts`), `paint/looks.json` says it for single parts, and `tools/paint` lays the owner's photos over the parts. Several equal parts (four pistons) are separate nodes that share one mesh.

`<folder>/<folder>.json`:

```json
{
  "parts": {
    "front-disc-left": {
      "name": "Brake disc, front left",
      "es": "Disco de freno delantero izquierdo",
      "id": "front-brake-disc",
      "catalogue": [{"page": 155, "fig": "3"}],
      "material": "cast iron",
      "exact": "catalogue",
      "source": "247 mm across, manual p. 301",
      "explode": [0.35, 0, 0],
      "step": 3
    }
  }
}
```

- `id` is the same for equal parts on different corners or cylinders. Where the diagnosis guide has the part, use the guide's `id`: then a problem there lights the part up.
- `catalogue` gives the page of the drawing (`docs/catalogue/pages`) and the number on it.
- `exact` says where the size comes from: `manual`, `catalogue`, `scan` (measured in the photos or the scan), `drawing` (proportions of a drawing with a known size in it) or `estimated`.
- `versions` names the versions of the car that have the part, if not all do. `like` is the part in whose place it is then, if its name does not begin with that one's: a `steel-wheel-front-left` turns and steers as the `wheel-front-left` does. `lift` moves something thin off what it lies on, in metres, or the two show through each other.
- `moves` is what moves by itself within a part while the car runs, such as the needles of the instruments. In the model file the material of what moves has a mark behind an @, such as `orange plastic @speed`, and here that mark says how it moves: it turns `about` a line through `point`, right-handed, or goes `along` a way. `scale` has pairs of a reading and the angle or the way that belongs to it, and `drawn` is where it stands in the model. `web/src/viewer/car/works.ts` knows which reading belongs to which mark.
- `explode` is how far the part moves, in metres, when the car is taken apart. `step` is the order in which it comes off, 1 first.
- Left and right are the car's own: the driver sits on the left.

## Plans

`plans.json` says how the car is laid out on the website's floor plans: one plan for each system, and in it the assemblies that a mechanic takes off as one thing. Every part belongs to the first assembly that names it. After a change, or when a model has changed, `python tools/apart.py` works out where everything goes: the assemblies of an opened plan, the parts of an opened assembly, and what is connected with what.

## Rules

- Every size goes into one measurements file per folder, with its source. Never pass off a guess as a measurement.
- Run Blender, CadQuery and anything else that needs much memory through `tools/heavy <command>`. It lets one such job run at a time: this Mac has 16 GB, and several agents share it.
- Look at renders critically, next to the drawing or the photo, before calling a part done.
