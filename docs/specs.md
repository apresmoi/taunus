# Taunus repair data

Edit [specs.json](specs.json) and run `python3 tools/specs.py` from the repository root. The script checks the references and writes a compact copy to `web/public/specs.json`. It runs without the private scans.

The figures cover Argentine Taunus models. Use Ford’s owner’s manual for 1981–85 and the workshop manual for 1974–80. Where they differ, check the year and equipment on the line. A workshop figure alone does not establish that a later variant uses the same setting. Ford’s parts catalogue supplies part numbers, including the belts for different accessory drives.

Each group and entry has a unique `id`, English `name` and Spanish `es`. An entry names its `group` and adds search terms in `also`. The `often` flag marks frequent lookups. A `part` links to a guide entry or model node. Each line needs `what`, `value` and `source`. Add `for` for a particular version and `detail` for a connection or qualification. Use `say` for a condition and `doubt` for conflicting or unclear print. Bolt orders show the numbered positions from above in `rows`, with `front` naming the engine’s front edge.

Check every figure against its scan. Source labels such as `owner's manual 100`, `manual 114` and `catalogue 246` point to page images in the book viewer. The early wiring colours also use Ford’s figure 257 and its colour key preserved with the circuit sources. The workshop scan refers to the missing fold-out on page 273. Keep only facts in the public file and leave out photographs, drawings and individual vehicle observations.

The publisher derives each line’s optional `fits` from the English conditions. Extend `CONDITIONS` for a new spelling. An empty rule keeps an equipment or load condition visible. The year limits are inclusive, so a version that spans a change shows both dated lines. The timing table separates late manual and automatic cars from the early setting. The 2.3 displacement includes SP for coolant, towing and vacuum. A separate SP row takes precedence in engine and trim tables. The four-speed oil and ratios do not describe the SP5. Run `python3 tools/lang.py` after publishing to carry the same rules into Spanish.
