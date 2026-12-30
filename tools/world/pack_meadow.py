"""Pack side views of single plants, a strip of pasture and the rows of the four crops, with transparent gutters for filtering."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw

random.seed(761)
out = Path(__file__).resolve().parents[2] / 'web/public/world'
atlas = Image.new('RGBA', (1024, 1536))
plants = []
for path in sorted(Path('meadow').glob('*.png')):
    if not path.name.startswith(('grass_medium_', 'weed_plant_', 'shrub_')):
        continue
    image = Image.open(path).convert('RGBA')
    image = image.crop(image.getbbox())
    if path.name.startswith('shrub'):
        # The scan contains nine separate plants in a row.
        cluster = Image.new('RGBA', (110, 80))
        for start, end, x, y in [(311, 350, 0, 11), (363, 406, 64, 8), (60, 109, 29, 0)]:
            cluster.alpha_composite(image.crop((start, 0, end, image.height)), (x, y))
        image = cluster.crop(cluster.getbbox())
    pixels = np.array(image)
    green = pixels[:, :, 1].astype(float)
    # Retain the sunlit edges but bring the different scans to the same exposure.
    gain = 105 / np.median(green[pixels[:, :, 3] > 100])
    pixels[:, :, :3] = np.clip((green * gain)[:, :, None] * [.96, 1, .66], 0, 255)
    plants.append(Image.fromarray(pixels))

for i in range(12):
    patch = Image.new('RGBA', (256, 256))
    for j in range([14, 9, 12, 7, 16, 13, 6, 11, 7, 5, 3, 1][i]):
        index = random.choice([0, 1, 2, 3, 4, 5]) if i < 8 else [7, 8, 0, 6][i - 8]
        plant = plants[index]
        height = random.randint(112, 242) if i != 11 else 242
        width = min(246, int(height * plant.width / plant.height))
        if random.random() < .5:
            plant = plant.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        patch.alpha_composite(plant.resize((width, height)), (random.randint(4, 252 - width), 255 - height))
    # Estimated flechilla blades bow under their own weight. The thinner
    # flowering stems stand above the bent leaves and break the silhouette.
    if i < 11:
        draw = ImageDraw.Draw(patch)
        for blade in range(135 if i < 8 else 66):
            base = random.uniform(60, 196)
            reach = random.uniform(-base + 5, 251 - base)
            seed = blade % 17 == 0
            height = random.uniform(176, 234) if seed else random.uniform(53, 196)
            bow = 0.04 if seed else random.uniform(0.08, 0.51)
            light = random.randint(61, 176)
            points = []
            for step in range(10):
                share = step / 9
                x = base + reach * share ** 1.65
                y = 255 - height * share * (1 - bow * share ** 2)
                points.append((x, y))
            draw.line(points, (light, light, int(.71 * light), 234), width=1)
            if seed:
                draw.line(points[-2:], (192, 166, 108, 246), width=2)
    atlas.paste(patch, (256 * (i % 4), 256 * (i // 4)))
strip = Image.new('RGBA', (1024, 128))
for j in range(45):
    height = random.randint(55, 120)
    plant = plants[random.randrange(6)].resize((random.randint(43, 109), height))
    strip.alpha_composite(plant, (random.randint(-55, 995), 127 - height))
atlas.paste(strip, (0, 768))

# The rendered crops, from the ground up. The same light falls on all of them as on the grass.
at = 896
for name, height in [('stubble', 128), ('maize', 256), ('wheat', 128), ('soy', 128)]:
    row = np.array(Image.open(Path('crops') / f'{name}.png').convert('RGBa').resize((1024, height), Image.Resampling.BOX).convert('RGBA'))
    row[:, :, :3] = np.clip(row[:, :, :3] * 1.34, 0, 255)
    row[0, :, 3] = 0
    atlas.paste(Image.fromarray(row), (0, at))
    at += height
atlas.save(out / 'meadow.webp', quality=72, alpha_quality=70, method=6)
