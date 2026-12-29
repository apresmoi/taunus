# Taunus

The Ford Taunus in 3D, to find out what is wrong with one and to take it apart without getting dirty: an engine that really runs, every part, symptoms and what to check, wiring, figures from Ford's books, a tune-up step by step, and every version that Ford Argentina sold from 1974 to 1984 with its own cabin, engine bay and gearbox, in its colours and upholsteries.

It is at https://apresmoi.github.io/taunus/ in Argentine Spanish and at https://apresmoi.github.io/taunus/en/ in English. GitHub builds that from this repository whenever `main` changes (`.github/workflows/pages.yml`).

*En castellano: el Ford Taunus en 3D, para encontrar qué le pasa y desarmarlo sin ensuciarse. Un motor que anda de verdad, cada pieza, síntomas y qué revisar, el circuito eléctrico, los datos de los libros de Ford, la puesta a punto paso a paso y todas las versiones que vendió Ford Argentina de 1974 a 1984, cada una con su interior, su vano motor y su caja, en sus colores y tapizados.*

## Open it on your computer

```
cd web && npm install && npm run build && python3 ../tools/serve.py
```

Then it is at http://localhost:4180.

| Page | What it does |
| --- | --- |
| **3D car** | turn it, open it, look through it, light up a system such as the brakes, take parts off, see it as any version that Ford sold, in its paints and upholsteries. The name at the top left changes the model, at once and on every page |
| **Running** | start the engine, hear it, and take the car out on a road of six kilometres, from behind it, at its wheel or watching it go by. Nothing in there is a recording or an animation: gas, sparks, petrol, oil, currents, iron, springs and tyres are worked out 48,000 times a second, for each version with its own engine, carburettor, exhaust, gears and weight. It rolls and dives on its springs, can stall, skid, roll over and hit a tree, which bends its sheets and breaks its glass. Let air out of a tyre and see it sink. Change to another model while you drive, and drive on in that one. Look into the cylinders, the gearbox, the pipes and the wires while they work, slow it down, measure it, and break it: some fifty faults, from a plug lead that is off to a timing belt that has jumped, sound and behave as they do because their cause is there |
| **Parts** | the car taken apart one level at a time: twelve systems, their assemblies, and the parts of these |
| **Diagnose** | from what you notice to the cause, one check after the other, with the causes to hear and see on the running car |
| **Data** | the figures that one looks up again and again, with a search of its own: torques, gaps, belts, fuses, wire colours |
| **Tune-up** | engine and carburettor checks with the tools you have. Your readings stay in your browser |
| **Models** | every Taunus of the family with its colours. Those with a 3D body open in the colour that you pick. **Two side by side** shows two of them from the same place: turn one and the other turns, with their figures below. **Yours, as it is** makes one look like your own: the colour and the seats out of your photos, the photos themselves laid on the bodywork, burnt paint, rust and patches with a brush. It all stays in your browser |

The field at the top finds all of it, in English or Spanish. The card of every part has Ford's number, figures, what has to come off first, faults, and words to search for it on MercadoLibre and Google. Every view has an address of its own, such as `/1983-gt-coupe/plans/engine/pistons`, and the same one behind `/en` in English.

The black GT SP5 that greets you is modelled after a real car, with Ford's own parts wherever that one has something else. The other three bodies come from Ford's dimensioned drawings and photos.

## Your own car

What is known about one particular car stays out of all this. It has a folder of its own, `cars/<id>/mine/`, which Git ignores. Where it exists, the website on that computer has a page **My car** more: what photos and recordings of the car showed, where its noises come from, how far it has moved away from what Ford built, and remarks beside the general texts. The scans of Ford's books are only there as well, because they belong to others. The build finds out what is there and leaves the rest out. So don't put a `web/dist` that was built with these on a public server.

## What is where

| Folder | What |
| --- | --- |
| `cars/` | a folder for each body of the Taunus. See below |
| `web/` | the website, a React app around 3D scenes. `web/README.md` says how it is arranged and how to change it |
| `lang/` | the Spanish of every text, and in `glossary.md` how to write it. The sources are in English |
| `tools/` | the scripts that make what the website shows. They work on the car that `CAR` names, and `tools/places.py` tells them where things are |
| `docs/family/` | every version of the Taunus from 1970 to 1994, its paints, and in `trims.json` its upholstery by Ford's codes, with sources |
| `docs/specs.json` | the figures on the page Data, each with the page of the book that it comes from |

`cars/1983-gt-coupe/` has a whole car. Where there is a `FORMAT.md`, start with that. The others (`1974-gxl-saloon`, `1975-gt-coupe`, `1981-ghia-saloon`) only have a body of their own in `models/body`, and `fits.json`, which says what they take from the first one. `cars/fitted/` is no car: it has what Ford fitted to each of the ten Argentine versions where the first car has something else, such as dashboards, seats and door panels, and `FORMAT.md` in there says how that is built.

| In the car's folder | What |
| --- | --- |
| `car.json` | what it is: year, engine, trim. Also for choosing the right part numbers |
| `models/` | true-size models of its parts, built by scripts |
| `guide/` | the diagnosis: problems, checks, parts, and what has to come off before each (`removal.json`) |
| `circuits/` | the electrical circuits |
| `tuning/` | engine checks, mixture, tools and prices |
| `search/` | words for looking up each part on the web, and the sizes of hoses, belts and cables |
| `shop/` | parts for it that shops sell |
| `paint/` | how single parts look (`looks.json`) and the painted bands that Ford's versions had (`stripes.json`) |

## Change something

The website shows copies. After changing a source, run its script, then `python3 tools/lang.py`, which writes the Spanish files and says which texts still have no Spanish in `lang/es/`, and then `npm run build` in `web/`. The first five are in the car's folder:

| Changed | Run |
| --- | --- |
| `guide/` | `python3 cars/1983-gt-coupe/guide/check.py`, then `python tools/guide.py` |
| `circuits/` | `python3 cars/1983-gt-coupe/circuits/check.py`, then `python tools/circuits.py` |
| `tuning/` | `python3 tools/tuning.py` (includes the data check) |
| `search/` | `python3 cars/1983-gt-coupe/search/check.py`, then `python3 tools/search.py` |
| `shop/` | `python tools/shop.py` |
| a model in `models/`, or `paint/` | the model's own build script, then `python tools/models.py`, which packs the shapes for the website and finds out from where each part can be seen, `python tools/apart.py` and `python3 tools/search.py`. It also writes the ways of petrol, water, oil, gas and current (`tools/flows.py`). `models/fit.py` finds parts of different groups that run into each other. For another car put `CAR=1975-gt-coupe` in front |
| anything in `cars/fitted/` | `python cars/fitted/build.py`, which writes `models/fitted/` of all four bodies, then `python tools/models.py` for each of them |
| `docs/specs.json` | `python3 tools/specs.py` (includes the data check) |
| `docs/family`, or the body of any car | `python tools/family.py`. `python3 tools/trims.py` checks the upholstery |

The scripts need Python 3.12 with the packages in `tools/requirements.txt`. Whatever needs much memory goes through `tools/heavy`, which runs one such job at a time.

## From photos to 3D

The tools that made the first car out of photos of a real one can do it for another. They read `*.jpg` in this folder and `photos-1614/`, which Git ignores, and write into `cars/<id>/mine/` and the car's private files:

1. On Google Colab: `tools/colab/solve.py` finds where each photo was taken, `prepare.py` brings that into the engine model's coordinates.
2. `tools/photos.py` makes the lens-corrected copies and camera files for the website.
3. `tools/reconstruct.swift` builds the scan of the engine bay on a Mac, `tools/to_glb.py` makes it fit for the web, `tools/calibrate.py` brings its cameras in line with it, and `tools/parts.py` finds the parts on it.
4. `tools/colab/train.py` trains the cabin scene. The bodywork cannot be reconstructed from photos, because it mirrors its surroundings, so the bodywork in `models/body` is modelled by hand and fitted to the photos.
5. `tools/colab/shapes.sh` turns single pictures into 3D shapes, for parts that no photo shows all around.
6. `tools/heavy python tools/paint/paint.py` lays the photos on every group of parts that has changed, then `python tools/models.py`. `tools/paint/look.py` shows the result.
7. `tools/book.py` and `tools/manual.py` make Ford's books readable, for who has them scanned.

Each script explains its arguments at the top.
