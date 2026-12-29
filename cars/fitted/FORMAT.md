# What Ford fitted

The 1983 coupé of `../1983-gt-coupe` was measured down to its switches, but it is one owner's car: its seats, mats and radio are its own. This folder builds what the ten Argentine versions had instead. Ford kept the dashboard's steel body and pad (74BG-T04562, 74BG-T04411), the floor, the heater, the column and the frames of the seats from 1974 to 1984, so these parts are lent from the measured car. So are the engine's inside, the suspension and most of what is bolted to them. The rest is made here: the cabins in `cabin/`, and in `engine/` what is under the bonnet and under the floor.

| File | What |
| --- | --- |
| `kit.py` | the versions, `Part`, the names of the materials, and all drawing tools of the measured car (`from kit import *`) |
| `equipment.json` | which parts of the measured car each version shares, with the reason, and how they look on it |
| `looks.json` | colours and finishes of what is made here, but for what takes those of the upholstery |
| `../../docs/family/trims.json` | the upholstery: Ford's codes, colours and cloths, and which surface has which |
| `cabin/fascia.py` | frame round the instruments, glovebox lid, vent panel, the instruments of the 2.0, radios, early switches and ashtray |
| `cabin/wheels.py` | steering wheels |
| `cabin/consoles.py` | consoles, gauges and clocks in them, gear levers, knobs and gaiters, the early cover of the handbrake |
| `cabin/chairs.py` | front seats and headrests |
| `cabin/benches.py` | rear seats and the shelves behind them |
| `cabin/panels.py`, `cabin/panels_saloon.py` | door and side panels, armrests, cranks and handles, of the coupés and of the saloons |
| `cabin/linings.py` | pillars, belts, handles, sill plates, the roof console of the SP5, the rubber floor of the L, the pad on the bulkhead |
| `cabin/headliner.py` | the lining of the roof over its bows, and the rubber round the windows |
| `engine/covers.py` | the painted valve covers with their caps |
| `engine/intake.py` | the three carburettors, air filters, snorkels and the remote oil bath filter of the early cars |
| `engine/exhausts.py` | the cast manifold, the headers of the SP, pipes and silencers. `exhausts.json` has their lengths, diameters and centre lines for the simulation of the gas |
| `engine/ignition.py` | the distributor with breaker, weights and condenser. How its parts move stands at the top of the file |
| `engine/belts_and_bottles.py` | pulleys and belts without compressor or power steering, batteries, fuse boxes, bottles, chrome |
| `engine/gearbox.py` | the four-speed gearbox. `gearbox-early.json` and `gearbox-late.json` say how it and the wheels turn, as `drivetrain.json` does for the five-speed |
| `engine/underneath.py` | what differs under the floor and in the boot: longer rails and floor of the saloons, shelf, seals, looms, spare wheel |
| `build.py` | writes `models/fitted/` of each car. The website loads that of the 1983 coupé only for its versions |
| `look.py` | draws a cabin from twelve places |

## The versions

| Name in `kit.py` | What | Years |
| --- | --- | --- |
| `L74` | saloon L, 2.0 | 1974–80 |
| `GXL` | saloon GXL, 2.3 | 1974–80 |
| `GT75` | coupé GT, 2.3 | 1975–80 |
| `SP79` | coupé GT SP, 2.3 SP | 1979–80 |
| `L81` | saloon L, 2.0 | 1981–84 |
| `GHIA`, `GHIAS` | saloon Ghia, and Ghia S with the engine of the SP | 1981–84 |
| `GT81` | coupé GT, 2.3 | 1981–83 |
| `SP81` | coupé GT SP, 2.3 SP | 1981–83 |
| `SP5` | coupé GT SP5, five gears | 1983 |

## A module

Has a function `parts()` that yields `kit.Part`, one for each thing that a mechanic would hold in the hand. A part says in `versions` who has it, so one shape serves several versions. Its `key` is unique in every car and ends in what tells it from its sisters: `steering-wheel-gt`, `front-seat-backrest-left-high`. Its `id` is the same for the same kind of thing, and is that of the measured car's part if there is one (`steering-wheel`, `front-seat-backrest`): then the diagnosis lights it up.

`group` says where it belongs: `inside`, `accessories`, `systems`, `drivetrain`, `front`, `engine`, `wiring` or `structure`, as on the measured car.

`shape` is a `Mesh` or a solid, or `{material: shape}` for something of several materials, such as a seat with its cloth. Give a part that is there twice a function for `shape`, or the same object, and a `place`: then it is stored once.

**Materials.** Those in `kit.TRIMMED` take the colour and the cloth of the chosen upholstery. The website draws pleats, squares, stripes, houndstooth and ribs on `seat cloth` and `panel cloth` as a pattern with relief, so build these surfaces smooth, and build only the welts round them and the larger seams as shape. Everything else is in `kit.PLAIN`. Add a material there if none fits, never a second name for the same look.

**What moves by itself** in a part, such as a needle, has its material marked with an @ behind it: `red plastic @speed`. `moves` of the part says how, as in the measured car's `FORMAT.md`.

**Rules**

- Millimetres in the car's frame, as in the measured car. `M` has its measurements, `skin_x`, `DASH`, `FACE`, `CONSOLE` its planes. Where a part meets a lent one, take its place from there.
- Look at the picture first, then draw, then hold `look.py` next to the picture and say what differs. Correct that, at least twice. Proportions come before detail.
- Parts must not run into each other, nor lie in the same plane: 1 mm apart at least, or they flicker. `build.py` keeps door and side panels 4 mm behind what one sees from outside on each body (`kept_inside` in `kit.py`).
- Every surface that one sees from a seat or through an open door is closed. No holes, no floating things.
- Round what is round: seats, armrests and rims have soft edges. Use `skin()` with a distance field for these, as `seats.py` of the measured car does.
- Triangles: a seat's backrest or cushion up to 7,000, a steering wheel 9,000, a console 6,000, a door panel 4,000, a small part 300 to 1,500.
- Every number has its origin beside it: `[c 175]` a page of Ford's parts catalogue, `[p name]` a photo or brochure, `[m]` the measured car, `[e]` an estimate. In `source` say it in words, and `exact` is `scan` only for what the measured car has.
- `name` is plain English, `es` the word that a workshop in Argentina uses (`lang/glossary.md`).
- Plain English names in the code, full sentences as comments, no brand names on surfaces but Ford's.

## Who has what of the measured car

`equipment.json` decides it, and the script stops if a part is left without an answer. `groups` names the groups that are decided here at all. `lent` has patterns for `group/part` with the versions that share it and `why`: a page of the catalogue, a photo, or that it is the owner's own. What no pattern names is the owner's, and no version has it. `looks` gives lent parts another colour or finish on some versions, and `gone` takes away what is of one material, such as the piping of a seat.

## Building and looking

```
~/.venvs/taunus-accessories/bin/python cars/fitted/look.py 1975-gt-coupe/gt --views driver,seats --only chairs
tools/heavy ~/.venvs/taunus-accessories/bin/python cars/fitted/build.py --only chairs
```

`look.py` takes a few seconds with `--only`, and shows what the version shares with the measured car around it. `build.py` without `--only` writes the models of all four bodies.
