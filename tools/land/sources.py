"""Read projected Copernicus rasters and Overpass geometry in the scratch directory."""
import json
from pathlib import Path

import numpy as np
import pyproj

root = Path(__file__).resolve().parents[2]
world = root / 'web/public/world/land'
simulation = root / 'web/src/sim/land'
projection = '+proj=tmerc +lat_0=-38.10 +lon_0=-61.85 +k=1 +datum=WGS84 +units=m'


def fetch():
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import reproject, Resampling

    def read(url, method, dtype):
        out = np.zeros((2700, 3000), dtype)
        with rasterio.open(url) as source:
            reproject(rasterio.band(source, 1), out, dst_transform=from_origin(-15000, 13500, 10, 10),
                      dst_crs=projection, resampling=method)
        return out

    with rasterio.Env(AWS_NO_SIGN_REQUEST='YES', GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',
                      CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif'):
        heights = np.zeros((2700, 3000), 'f4')
        for lat, lon in [(39, 62), (38, 62), (39, 63), (38, 63)]:
            name = f'Copernicus_DSM_COG_10_S{lat:02d}_00_W{lon:03d}_00_DEM'
            part = read(f'https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif', Resampling.cubic, 'f4')
            heights = np.where(heights == 0, part, heights)
        np.save('dem.npy', heights)
        bands = np.zeros((4, 2700, 3000), 'u2')
        for tile in ['NC', 'PC', 'ND', 'PD']:
            base = f'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/20/H/{tile}/2026/11'
            for index, name in enumerate(['B02', 'B03', 'B04', 'B08']):
                part = read(f'{base}/S2C_20H{tile}_20261126_0_L2A/{name}.tif', Resampling.bilinear, 'u2')
                bands[index] = np.where(bands[index] == 0, part, bands[index])
        np.save('bands.npy', bands)


if __name__ == '__main__':
    fetch()
else:
    to = pyproj.Transformer.from_crs('EPSG:4326', projection, always_xy=True).transform
    ways = {e['id']: e for e in json.load(open('osm.json'))['elements'] if e['type'] == 'way'}
    bands = np.load('bands.npy', mmap_mode='r')
    heights = np.load('dem.npy', mmap_mode='r')


def way(number):
    # X points to the left of a northbound car. Keep floats small around the route.
    return np.array([(6000 - x, 8500 + y) for x, y in
                     (to(p['lon'], p['lat']) for p in ways[number]['geometry'])])


def sample(data, x, z):
    col = np.clip((20995 - x) / 10, 0, 2999)
    row = np.clip((21995 - z) / 10, 0, 2699)
    i, j = col.astype(int), row.astype(int)
    u, v = np.minimum(2999, i + 1), np.minimum(2699, j + 1)
    a, b = col - i, row - j
    return ((1 - b) * ((1 - a) * data[..., j, i] + a * data[..., j, u]) +
            b * ((1 - a) * data[..., v, i] + a * data[..., v, u]))
