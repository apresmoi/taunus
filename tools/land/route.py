"""Smooth the mapped junctions, resurvey by arc length and remove canopy from the vertical profile."""
import base64
import json

import numpy as np
from shapely.geometry import LineString, Point

from sources import bands, heights, sample, simulation, way, ways


def smooth(values, sigma):
    radius = int(sigma * 4)
    weights = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    return np.convolve(np.pad(values, radius, mode='wrap'), weights / weights.sum(), 'valid')


def stations(path):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]


def alignment():
    # Enter beside the station, then take La Plata, Pavón, San Pedro, Rincón and Corrales.
    pieces = [way(1308838757), way(678043424), way(678043423), way(678151125)[::-1], way(678151124),
              way(610057167)[:5], way(97845125)[:4], way(97845158)[5:8], way(97845136)[8::-1],
              way(97845120), way(1314173608), way(112707684)[::-1], way(961391337)[::-1], way(97845155)[::-1],
              way(678043425)[::-1], way(678043426)[::-1], way(192818831)[::-1], way(1308838758)[::-1]]
    for a, b in zip(pieces, pieces[1:] + pieces[:1]):
        assert np.linalg.norm(a[-1] - b[0]) < .1
    raw = np.vstack([part[:-1] for part in pieces] + [pieces[0][:1]])
    distance = stations(raw)
    step = np.arange(round(distance[-1]))
    path = np.array([smooth(np.interp(step, distance, axis), 16) for axis in raw.T]).T
    path = np.roll(path, -85, axis=0)
    path = np.vstack((path, path[0]))
    distance = stations(path)
    # Round to a whole collision bin, keeping the mapped coordinates.
    count = round(distance[-1] / 5) * 5
    sample_at = np.linspace(0, distance[-1], count, endpoint=False)
    points = np.array([np.interp(sample_at, distance, axis) for axis in path.T]).T
    dx, dz = (np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0)).T
    heading = np.unwrap(np.arctan2(dx, dz))
    return points, heading, distance[-1] / count


points, angle, step = alignment()
line = LineString(np.vstack((points, points[0])))
length = len(points)
left = np.stack((np.cos(angle), -np.sin(angle)), axis=1)
railway = np.vstack([way(k)[:-1] for k in [1308838759, 849522699, 598445039]] + [way(598445034)])
rail = LineString(railway)


def where(point):
    return round(line.project(Point(point)) / step) % length


def ends(number):
    return sorted(where(point) for point in way(number)[[0, -1]])


bridge = ends(678043424)
ford = ends(678043426)
crossings = sorted(line.project(point) / step for point in line.intersection(rail).geoms)
village = [where(way(610057167)[0]), where(way(961391337)[0])]
gravel = [where(way(97845155)[-1]), length - 89]
corners = [where(way(k)[i]) for k, i in [(610057167, 4), (97845125, 3), (97845158, 7),
                                         (97845136, 0), (1314173608, 1), (961391337, 0)]]
streets = set()
for number, item in ways.items():
    if item['tags'].get('highway') != 'residential':
        continue
    for point in way(number):
        if line.distance(Point(point)) < 3:
            station = where(point)
            if village[0] < station < village[1]:
                streets.add(station)


def elevation(x, z):
    # A local lower envelope removes most of the roofs and tall crowns in the DSM.
    low = sample(heights, x, z)
    for dx, dz in [(30, 0), (-30, 0), (0, 30), (0, -30), (22, 22), (-22, -22), (22, -22), (-22, 22)]:
        low = np.minimum(low, sample(heights, x + dx, z + dz) + .65)
    return low - 250


grade = smooth(elevation(*points.T), 62)
for start, end, lift in [(bridge[0], bridge[1], 1.8), (ford[0], ford[1], -1.05)]:
    centre = (start + end) // 2
    grade += lift * np.exp(-.5 * ((np.arange(length) - centre) / 61) ** 2)
    grade[start:end + 1] = np.linspace(grade[start], grade[end], end - start + 1)
grade = smooth(grade, 9)


def packed(array, dtype):
    return base64.b64encode(array.astype(dtype).tobytes()).decode()


def margins(side):
    sites = points + left * side * 54
    blue, green, red, infrared = (smooth(band, 13) for band in sample(bands, *sites.T))
    vegetation = (infrared - red) / (infrared + red + 1)
    cover = np.select([(red < 300) & (infrared < 3500), vegetation > .72, vegetation > .60, vegetation > .47, red > 1630,
                       red > 1230, vegetation < .22], [12, 8, 9, 2, 5, 7, 6], default=1)
    pale = np.clip((red - 350) / 1470, 0, 1)
    cut = np.clip(elevation(*sites.T) - grade, -8, 7.9)
    return packed(np.stack((cover, pale * 255, (cut + 8) * 16), axis=1)[::10], 'u1')


if __name__ == '__main__':
    x, z = np.meshgrid(np.arange(-2600, 1801, 20), np.arange(-3600, 3401, 20))
    ground = elevation(x, z)
    for axis in [0, 1]:
        ground = np.apply_along_axis(lambda row: np.convolve(np.pad(row, 2, mode='edge'),
                                     np.array([1, 4, 6, 4, 1]) / 16, 'valid'), axis, ground)
    # The centreline is stored as successive microradians. Interpolate the heights every five metres.
    survey = dict(length=length, step=step, start=[*points[0], angle[0]],
                  turns=packed(np.diff(np.round(angle * 1e6)), '<i4'),
                  heights=packed(np.round(grade[::5] * 1000), '<i4'),
                  bridge=bridge, ford=ford, village=village, gravel=gravel,
                  crossings=crossings, corners=corners, streets=sorted(streets),
                  right=margins(-1), left=margins(1))
    print({k: v for k, v in survey.items() if not isinstance(v, str)})
    print('extreme curvature', np.max(np.abs(np.diff(angle))), 'max grade', np.max(abs(np.diff(grade))))
    print('profile', [(i, round(grade[i], 1)) for i in range(0, length, 250)])
    (simulation / 'survey.json').write_text(json.dumps(survey, separators=(',', ':')) + '\n')
    # What differs from the slope of the three neighbours to the south and west. Most of it is less than ten centimetres.
    changes = np.diff(np.diff(np.round(ground * 100).astype(int), axis=0, prepend=0), axis=1, prepend=0)
    (simulation / 'heights.json').write_text(json.dumps({'changes': changes.ravel().tolist()}, separators=(',', ':')) + '\n')
