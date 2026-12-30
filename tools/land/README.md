# Sierra de la Ventana to Saldungaray

Use Python 3 with NumPy, Shapely 2, pyproj, rasterio and Pillow with WebP support. Work in an empty scratch directory. Keep the original downloads there. The last three commands write the packed surveys in `web/src/sim/land` and the meshes and field colours in `web/public/world/land`.

```sh
tools="$PWD/tools/land"
cd "$(mktemp -d)"
curl --fail --data-urlencode "data@$tools/roads.ql" https://overpass-api.de/api/interpreter -o osm.json
python3 "$tools/sources.py"
python3 "$tools/route.py"
python3 "$tools/groves.py"
python3 "$tools/terrain.py"
```

The map is from OpenStreetMap contributors, under the [Open Database Licence](https://www.openstreetmap.org/copyright). The extract used here was dated 2026-12-29 19:33 UTC. The road and track geometry derived from it is available under the same licence. Check the way IDs in the scripts if the map changes. Follow RP 72, then Avenida Gil, La Plata, Pavón, San Pedro, Rincón, Corrales and 106-10. Smooth the polyline with a Gaussian in distance, resample by arc length and start on the straight 85 m past the junction. The turn increments are signed microradians. Road heights are in millimetres every five metres. The local grid is in centimetres every twenty metres, and each number in it is by how much a height differs from the slope of its three neighbours to the south and west. X is west, Z north, centred on (6000, -8500) in a WGS84 transverse Mercator projection about 38.10° S, 61.85° W. The vertical origin is 250 m above the DEM datum.

The height data was produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. See [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM). This work contains modified Copernicus Sentinel data 2026. The image is a reflectance stretch of the Sentinel-2 L2A pass of 26 November. Red and near infrared help locate woods and distinguish crops from dry vegetation. Species, crop labels, individual trees, setback, paving condition, buildings, road widths, drainage, crossfall and stream levels are estimates. The cobbles, road defects and hump are driving tests.

Each gzip mesh starts with a little-endian vertex count (32 bits). Three unsigned 16-bit values per point give west and north in half metres and elevation in 2 cm units, offset as in terrain.py. Sorted triangles follow in triples of unsigned 16-bit indices. The first is relative to the previous first index and the next two are relative to it. The graded road and ditches overlap the recessed strip inside this mesh.

The track, stream centre lines and side streets follow the same map. Each point has a nearby route station to assign it to a tile. Houses behind the shop fronts use estimated lots along those streets. The portal faces the diagonal of OpenStreetMap way 715102803. Its proportions, the station, the square and the farms are reconstructions.
