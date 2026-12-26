# The electrical circuits

`circuits.json` follows the current of each circuit from part to part, so that the website can show its way through the car. The looms are nodes of `cars/1983-gt-coupe/models/wiring/wiring.glb`. `python3 cars/1983-gt-coupe/circuits/check.py` finds unknown parts, looms, problems and colours.

- `problems`: ids from `cars/1983-gt-coupe/guide`. `live`: what must be on: `always`, `key I` (I or II), `key II`, `key III`, `lights` (light switch, no key), `lights, key I`, `engine running` or `unknown`.
- `ways`: each is one path. Its steps are of three kinds:
  - a part: `part` is an id of the guide, `name` stands in where the guide has none, `at` says which contact, `node` is a node of the wiring model.
  - a wire: `wire` is its colour, `loom` the looms it runs through, in the direction of the current. `nodes` names cables that other models hold, such as the battery cables.
  - an `earth`.
- Colours: A blue, B white, G grey, K pink, M brown, N black, O orange, P violet, R red, V green, Y yellow. The first letter is the base, the others are stripes. K isn't in the manual's list, but Ford has a pink wire.
- `sure`: `certain` when a photo of this car shows the wire and its contact, so that its job is clear. `likely` when a photo shows the wire but its job is only our reading, or when the colour comes from Ford's drawings: the manual's figures and the general diagram show the Taunus of 1974 to 1980. `unknown` otherwise, with an empty `wire`: a `note` tells what the photos show, and `book` gives Ford's old colour as a hint only, because the loom in the engine bay was made new with other colours.
- `measure`: the first place to measure. `notes`: what is not original or not known.
- `source`, `sources`: `manual 268`, `catalogue 199`, `owner's manual 104`, `photo 161704`, `photos`, `general` as in the guide. `diagram` (Ford's general diagram and its colour table) and `german diagram` lie in `sources/`.
- The sizes of the fuses stand with the parts of the guide: `fuse-box`, `headlamp-relay`, `heated-window-relay` and `ac-controls`.
