"""Locate trees and the Roca line relative to the new route."""
import json

import numpy as np
import shapely
from shapely.geometry import Point

from route import left, line, points, rail, where
from sources import bands, sample, simulation, way, ways


def thickets():
    # Dense, dark stands show a small visible return alongside a near infrared response.
    x, z = np.meshgrid(np.arange(-2400, 1880, 10), np.arange(-3500, 3560, 10))
    blue, green, red, infrared = sample(bands, x, z)
    trees = (red < 270) & (green < 458) & (infrared > 1720) & (infrared < 3620)
    sites = np.column_stack([x[trees], z[trees]])
    river = shapely.union_all([shapely.LineString(way(number)) for number, feature in ways.items()
                              if feature['tags'].get('waterway') == 'river'])
    rng = np.random.default_rng(8465)
    result = []
    for spot in sites:
        p = Point(spot)
        water = river.distance(p) < 40
        if line.distance(p) > 930 or (not water and rng.random() > .41):
            continue
        i = where(spot)
        d = np.dot(spot - points[i], left[i])
        if abs(d) < 10 or (5900 < i < 9040 and abs(d) < 26):
            continue
        result.append([i, round(d), int(water)])
    return result


def tracks():
    # Preserve the actual crossing angles and iron bridge ahead of the ford.
    distances = np.arange(0, rail.length, 5)
    nodes = [list(map(lambda x: round(x, 1), rail.interpolate(d).coords[0])) for d in distances]
    bridge = [round(rail.project(Point(p)) / 5) for p in way(598445039)[[0, -1]]]
    return [anchor(node) for node in nodes], bridge


def anchor(node):
    i = where(node)
    return [*node, i, round(float(np.dot(node - points[i], left[i])), 1)]


def water():
    # Clip both banks to the streamed corridor. Widths are estimated.
    result = []
    area = line.buffer(690)
    for number, feature in ways.items():
        tags = feature['tags']
        if tags.get('waterway') != 'river' and 'San Teófilo' not in tags.get('name', ''):
            continue
        if not tags.get('waterway'):
            continue
        for segment in shapely.get_parts(shapely.LineString(way(number)).intersection(area)):
            if segment.length < 3:
                continue
            path = shapely.segmentize(segment.simplify(2), 15)
            result.append([9 if tags['waterway'] == 'river' else 5,
                           [anchor([round(x, 1), round(z, 1)]) for x, z in path.coords]])
    return result


def blocks():
    # Inferred lots along mapped side streets, behind the detailed shop fronts.
    roads = [shapely.LineString(way(k)) for k, v in ways.items()
             if v['tags'].get('highway') == 'residential' and abs(way(k)[0, 0]+1300) < 1400
             and abs(way(k)[0, 1]+2930) < 850]
    streets = shapely.union_all(roads)
    rng = np.random.default_rng(321)
    occupied = set()
    lots = []
    for road in roads:
        for d in np.arange(10, road.length-3, 16):
            x, z = road.interpolate(d).coords[0]
            if line.distance(Point(x, z)) > 185:
                continue
            dx, dz = np.subtract(road.interpolate(d+1).coords[0], [x, z])
            for side in [-13, 13]:
                u, v = x + dz * side, z - dx * side
                key = (round(u/12), round(v/12))
                if key in occupied or streets.distance(Point(u, v)) < 9 or line.distance(Point(u, v)) < 28:
                    continue
                if -1060 < u < -880 and -3260 < v < -3114 or u < -1947 and v > -2870:
                    continue
                occupied.add(key)
                if rng.random() < .72:
                    lots.append([*anchor([round(u, 1), round(v, 1)]), round(float(np.arctan2(dx, dz)), 3)])
    return lots


if __name__ == '__main__':
    trees = thickets()
    track, span = tracks()
    print(len(trees), len(track), span)
    (simulation / 'groves.json').write_text(json.dumps(dict(trees=trees, track=track, span=span, water=water(), lots=blocks()),
                                                        separators=(',', ':')) + '\n')
