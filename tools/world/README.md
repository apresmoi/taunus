# Road photographs and tree renders

Run from the root of the repository after installing the web dependencies. Use Python 3 with NumPy, Pillow (WebP support) and OpenCV, curl, Node and Blender 5.2 with Cycles. The intermediate models, pictures and exported meshes stay in a scratch directory. The packed files and source credits go into `web/public/world`.

```sh
tools="$PWD/tools/world"
cd "$(mktemp -d)"
python3 "$tools/download.py"
blender -b --python-exit-code 1 --python "$tools/render.py"
python3 "$tools/pack.py"
python3 "$tools/roadbed.py"
cp kloofendal_48d_partly_cloudy_puresky.hdr sky.hdr
python3 "$tools/tree_pack.py" --scans
blender -b --python-exit-code 1 --python "$tools/portraits.py"
python3 "$tools/tree_pack.py"
python3 "$tools/asphalt.py"
python3 "$tools/halve.py"
```

The source catalogues and CC0 files come from Poly Haven. The brightest pixel in the 4096-wide Kloofendal photograph gives the sun elevation. The panorama turns to put it across the straight. The packer integrates the sky and direct sun separately, weighting each pixel by its solid angle and incidence on horizontal ground. The daylight colours in the viewer use those ratios with an estimated white balance and exposure.

The first tile of the spray atlas holds the grass. The tree packer keeps it and fills the next eight with Cycles renders of 24 hanging shoots and eight larger groups. Run the tree steps last whenever rebuilding the grass atlas.

The tree shapes, leaf dimensions, pipe taper and exposure are estimates. `trees.py` grows 14 individuals in metres. The first path is the trunk. Each subsequent path starts on a parent, and its radius depends on how many tips it feeds. The four bark repeat distances come from the Poly Haven texture catalogue in millimetres. The camera moves around each stationary tree in sixteen steps at 60 m, 1.6 m above ground. The HDR rotation aligns the bright pixel with the road sun.

`stems.bin` is a gzip stream. It starts with 32 bounding rectangles for the foliage atlas (four bytes per rectangle in tile pixels). Each tree starts with a little-endian byte count followed by paths. Each path has a one-byte point count and four 16-bit integers per point (X, Y, Z and radius in millimetres) followed at each point by one byte for the light reaching that ring. A zero count ends the paths. Seven 16-bit integers per spray follow, in thousandths (X, Y, Z, angle, span, template and estimated light). Light comes from accumulated leaf cover along vertical and sun rays. The viewer projects the same paths and tips into two mesh resolutions. It reflects some instances in the vertical plane through the sun. The portrait sheet and branch stream must be rebuilt together.

The grain and joints in the asphalt come from the original generators in `tarmac.ts`. `asphalt.py` has `tarmac.mjs` draw them and lays the four channels of the stones and the two of the cracks side by side in one grey picture, where they lose about 1 % of their range and take 40 % of the space. Only the size for the current device is loaded.

A phone keeps the other pictures at half their size as well. `halve.py` makes these in `web/public/world/half`, so that nobody fetches four times the pixels to throw them away. Run it again after any step that changes a picture, the meadow included.

For the verge and the fields, run Blender with `--background --python-exit-code 1 --python "$tools/meadow.py"` after downloading the sources, then the same with `crops.py`, then `python3 "$tools/pack_meadow.py"` in the same scratch directory. The first three rows of the picture hold individual clumps, weeds and scrub. The packer adds estimated flechilla blades and seed heads to these renders. The estimated daylight balance uses horizontal irradiance of (3.33, 3.35, 3.05) from the sun and (1.25, 1.45, 2.13) from the sky measured by pack.py. Below them lie five strips that repeat from side to side: pasture, stubble, maize, wheat and soy, of which the maize is 256 pixels high and the others 128. `crops.py` grows the last four leaf by leaf, sows them in rows and photographs these from the side under the Kloofendal sky. Their shapes, heights and distances are estimates. `crops.ts` in the viewer stands the strips up as rows, and near the car as pieces of plants that a wheel can press down. The satellite picture says how green or dry each field is. The rows of the picture are also listed in `light.ts`.

The cattle are one scanned cow. `cattle.mjs` and `cattle.py` pack her body, her movements and her photographed coat, whose sources are in `web/public/world/cattle/credits.json`. She is pied, so `coat.py` makes `plain.webp`, her coat without the white: it averages the red hair around each white place on the standing animal, not in the picture, where neighbours on her body often lie far apart. The shader tints the breeds of one colour from it and draws their white faces, socks and bellies itself. Run it after `cattle.py`.
