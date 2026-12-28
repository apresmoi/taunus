# The electrical circuits

Write for anyone with an Argentine Taunus from 1974 to 1984, with the 2.0 or 2.3 engine. Name the version or optional equipment when it matters. Put observations about the owner's own car in `mine/notes.json` beside these folders.

`circuits.json` follows the current of each circuit from part to part, so that the website can show its way through the car. The looms are nodes of `cars/1983-gt-coupe/models/wiring/wiring.glb`. `python3 cars/1983-gt-coupe/circuits/check.py` finds unknown parts, looms, problems and colours.

- `problems`: ids from `cars/1983-gt-coupe/guide`. `live`: what must be on: `always`, `key I` (I or II), `key II`, `key III`, `lights` (light switch, no key), `lights, key I`, `engine running` or `unknown`.
- `ways`: each is one path. Its steps are of three kinds:
  - a part: `part` is an id of the guide, `name` stands in where the guide has none, `at` says which contact, `node` is a node of the wiring model.
  - a wire: `wire` is its colour, `loom` the looms it runs through, in the direction of the current. `nodes` names cables that other models hold, such as the battery cables.
  - an `earth`.
- Colours: A blue, B white, G grey, K pink, M brown, N black, O orange, P violet, R red, V green, Y yellow. The first letter is the base, the others are stripes. K isn't in the manual's list, but Ford has a pink wire.
- `sure` is `certain` for a wire whose connection and purpose are clear on the example vehicle. This does not guarantee the same colour on another car. Use `likely` for inferred functions and colours from the 1974–80 drawings. For `unknown`, leave `wire` empty and give the older colour in `book` if known.
- `measure`: the first place to measure. `notes`: what is not original or not known.
- `source`, `sources`: `manual 268`, `catalogue 199`, `owner's manual 104`, `a 1983 GT SP5`, `general` as appropriate. Keep photo numbers in the private step notes. Count ways and steps from 1. `diagram` (Ford's general diagram and its colour table) and `german diagram` lie in `sources/`.
- The sizes of the fuses stand with the parts of the guide: `fuse-box`, `headlamp-relay`, `heated-window-relay` and `ac-controls`.
