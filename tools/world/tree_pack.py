"""Pack the Blender geometry, foliage, bark tiles and distant shelter belts."""
from pathlib import Path
import gzip
import numpy as np
import sys
import json
from random import Random
from PIL import Image, ImageEnhance
from download import fetch

out = Path(__file__).resolve().parents[2] / 'web/public/world'
sources = json.loads(Path('ph-textures.json').read_text())
credits = json.loads((out / 'credits.json').read_text())
barks = ['bark_bluegum', 'eucalyptus_bark', 'bark_platanus', 'bark_willow']


def scans():
    atlas = Image.new('RGB', (2048, 2048))
    for i, name in enumerate(barks):
        source = sources[name]
        url = 'https://polyhaven.com/a/' + name
        if not any(entry['from'] == url for entry in credits):
            credits.append({'name': source['name'], 'by': ', '.join(source['authors']),
                            'from': url, 'licence': 'CC0', 'used for': 'Bark'})
        if not Path(name + '.jpg').exists():
            files = json.loads(fetch('https://api.polyhaven.com/files/' + name, name + '.json').read_text())
            fetch(files['Diffuse']['1k']['jpg']['url'], name + '.jpg')
        atlas.paste(Image.open(name + '.jpg'), (i%2*1024, i//2*1024))
    (out / 'credits.json').write_text(json.dumps(credits, ensure_ascii=False, indent=2) + '\n')
    atlas.save(out / 'trunks.webp', quality=87)
    atlas.resize((1024, 1024)).save(out / 'trunks-small.webp', quality=82)


def twigs():
    atlas = Image.new('RGBA', (1536, 1152))
    atlas.paste(Image.open(out / 'sprays.webp').crop((0, 0, 384, 384)))
    sheet = Image.open('twigs.png')
    random = Random(682)
    for i in range(32):
        tile = Image.new('RGBA', (192, 192))
        for j in range(1 if i < 24 else 4):
            index = i if i < 24 else random.randrange(24)
            x, y = index%5*256, index//5*256
            twig = sheet.crop((x, y, x+256, y+256))
            size = 189 if i < 24 else 114
            tile.alpha_composite(twig.resize((size, size)), (1+j%2*75, 1+j//2*75))
        card = 1 + i//4
        atlas.paste(tile, (card%4*384+i%2*192, card//4*384+i//2%2*192))
    atlas.save(out / 'sprays.webp', quality=85)


def lit_paths(stem):
    """Bake estimated direct sun and skylight at the rings, in path order."""
    paths = []
    offset = 0
    while stem[offset]:
        count = stem[offset]
        paths.append(np.frombuffer(stem, '<f4', count*4, offset+1).reshape(-1, 4))
        offset += 1 + 16*count
    sprays = np.frombuffer(stem, '<f4', offset=offset+1).reshape(-1, 7)
    points = np.concatenate(paths)
    cover = np.zeros(len(points))
    for slope, weight in [(0, .36), (.903, .64)]:
        direction = np.array([slope, slope*.037])
        grid = {}
        for x, y, z, angle, span, template, light in sprays:
            key = tuple(np.floor(([x, y] + z*direction)*1.6).astype(int))
            grid.setdefault(key, []).append(z)
        for i, (x, y, z, radius) in enumerate(points):
            column, row = np.floor(([x, y] + z*direction)*1.6).astype(int)
            area = 0
            for dx, dy in [(0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)]:
                area += sum(tip > z for tip in grid.get((column+dx, row+dy), ())) * (.2 if dx or dy else 1)
            cover[i] += weight * np.exp(-.19 * area)
    result = bytearray()
    cursor = 0
    for path in paths:
        result.append(len(path))
        for point in path:
            result.extend(point.tobytes())
            result.append(round(255*cover[cursor]))
            cursor += 1
    result.extend(stem[offset:])
    return result


def limits():
    # Leave three texels around each twig for bilinear filtering.
    alpha = Image.open(out / 'sprays.webp').getchannel('A')
    bounds = bytearray()
    for i in range(32):
        card = 1 + i//4
        x = (card%4*2 + i%2)*192
        y = (card//4*2 + i//2%2)*192
        tile = alpha.crop((x, y, x+192, y+192))
        left, top, right, bottom = tile.point(lambda value: 255 if value > 16 else 0).getbbox()
        bounds.extend([max(1, left-3), max(1, top-3), min(191, right+3), min(191, bottom+3)])
    return bounds


def pack():
    scans()
    twigs()
    trees = []
    atlas = Image.new('RGBA', (4096, 3584))
    data = limits()
    for i in range(14):
        stem = lit_paths(Path(f'stem-{i}.bin').read_bytes())
        data.extend(len(stem).to_bytes(4, 'little'))
        data.extend(stem)
        for view in range(16):
            tree = Image.open(f'tree-{i}-{view}.png')
            atlas.paste(tree, (view*256, i*256))
            trees.append(tree.crop(tree.getbbox()))
    (out / 'stems.bin').write_bytes(gzip.compress(data, mtime=0))
    atlas.save(out / 'portraits.webp', quality=86)
    atlas.resize((2048, 1792)).save(out / 'portraits-small.webp', quality=81)
    belt_from(trees)

def belt_from(trees):
    random = Random(983)
    belt = Image.new('RGBA', (4096, 128))
    for layer in range(4):
        x = random.randrange(120)
        while x < belt.width:
            stand = random.randrange(14)
            top = random.uniform(16, 48 + 19*layer)
            for i in range(random.randrange(4, 22)):
                tree = trees[stand*16 + random.randrange(16)]
                height = int(top*random.uniform(.68, 1.13))
                width = int(tree.width*height/tree.height)
                tree = tree.resize((width, height), Image.Resampling.LANCZOS)
                tree = ImageEnhance.Brightness(tree).enhance(random.uniform(.74, 1.19))
                for offset in [x, x-belt.width]:
                    belt.alpha_composite(tree, (offset, 128-int(height*.87)))
                if random.random() < .88:
                    scrub = random.choice(trees[:48])
                    shrub = scrub.resize((int(height*.62), int(height*.5)))
                    for offset in [x, x-belt.width]:
                        belt.alpha_composite(shrub, (offset, 128-int(height*.36)))
                x += max(3, int(width * random.uniform(.22, .68)))
            x += random.randrange(38, 418)
    belt.save(out / 'windbreak.webp', quality=88)


if __name__ == '__main__':
    if "--scans" in sys.argv:
        scans()
    else:
        pack()
