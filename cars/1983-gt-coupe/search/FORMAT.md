# Looking for a part on the web

Write for anyone with an Argentine Taunus from 1974 to 1984, with the 2.0 or 2.3 engine. Name the version or optional equipment when it matters. Put observations about the owner's own car in `mine/notes.json` beside these folders.

The owner clicks a part or a hose on the 3D car and searches for it on MercadoLibre or Google. Two files say with which words, and what to compare before buying. `python tools/search.py` checks both and puts them on the website.

In both files a key is the name of a node in the 3D models (`cars/1983-gt-coupe/models/*/*.json`). A `*` stands for anything, so that equal parts share an entry: `front-brake-hose-*`. A key without a `*` wins over one with it, and a longer key over a shorter one. Two groups can use the same name for different things: `inside:oil-pressure-gauge` is the gauge, `accessories:oil-pressure-gauge` its sender.

In the published index, each entry keeps its matching key from `parts.json`, or from `hoses.json` when only that file has a match.

## `parts.json`: every part

```json
{
  "parts": {
    "water-pump": {
      "shops": ["bomba de agua Ford Taunus 2.3", "bomba de agua Ford Sierra 2.3"],
      "web": ["Ford Pinto OHC 2.0 water pump Cortina Taunus"],
      "numbers": [{"number": "81BR-8501-A", "page": 167, "fig": "1"}],
      "compare": "The pulley has to end up in line with the one on the crankshaft: compare the length of the shaft."
    }
  }
}
```

- `shops`: one to four searches for MercadoLibre Argentina, in the words that sellers there use. The most exact comes first, the widest last: the relevant Taunus version, other Fords that share the part, the part by its size. At most 60 characters each.
- `web`: up to three searches for Google, in English or German, for what is found abroad.
- `numbers`: Ford's number for the version listed, and where the parts book prints it. Leave it out when the book doesn't settle which one it is.
- `compare`: what to measure or look at before buying, for the owner, in one or two short sentences of plain English. Leave it out when there is nothing to say.

## `hoses.json`: what is sold by its size

Hoses, pipes, belts, cables, leads and clamps.

```json
{
  "parts": {
    "heater-hose-feed": {
      "what": "Heater hose, rubber with a woven layer",
      "carries": "hot coolant",
      "inside": {"mm": 16, "sure": "measured", "how": "The example steel pipe measures 16 mm across."},
      "outside": {"mm": 23, "sure": "measured", "how": "3D model, from the scan"},
      "length": {"mm": 430, "sure": "measured", "how": "Along the middle of the 3D model"},
      "ends": "Pushed 25 mm onto a steel pipe at both ends, with a worm clamp each",
      "ask": "50 cm de manguera de calefacción de 16 mm (5/8\") interior",
      "shops": ["manguera calefaccion 5/8 por metro"],
      "compare": "Buy 10 cm more than you need and cut it to length."
    }
  }
}
```

- `sure`: `measured` on a 1983 GT SP5 as an example, `book` when Ford's books or the maker give it, `usual` for what such a hose normally has, `guess` when even that is unknown. `how` says it in a few words. Leave a size out rather than invent it.
- `ask`: what to say at the counter, in Argentine Spanish.
- `shops`: takes the place of the one in `parts.json`.
