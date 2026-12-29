"""Bake the display transform and sun alignment into the upper hemisphere."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from download import materials, sky, plants

out = Path(__file__).resolve().parents[2] / 'web/public/world'
out.mkdir(exist_ok=True, parents=True)
sources = {}
for category in ['hdris', 'models', 'textures']:
    sources.update(json.loads(Path('ph-' + category + '.json').read_text()))


def credit(name, use):
    return {'name': sources[name]['name'], 'by': ', '.join(sources[name]['authors']),
            'from': 'https://polyhaven.com/a/' + name, 'licence': 'CC0', 'used for': use}


def save(image, name, quality=85):
    image.save(out / (name + '.webp'), quality=quality, method=6)


hdr = cv2.imread(sky + '.hdr', -1)[:1024, :, ::-1]
# The brightest pixel is at (2437, 479). Set the bearing to -88 degrees.
hdr = np.roll(hdr, -2437 - 1000, axis=1)
elevation = np.arange(1024)[::-1] * np.pi / 2048
for mask in [hdr[:, :, 0] > 20, hdr[:, :, 0] <= 20]:
    print('Horizontal irradiance', (hdr * mask[:, :, None] *
          np.sin(elevation[:, None, None]) * np.cos(elevation[:, None, None])).sum((0, 1)) * (np.pi / 2048)**2)
light = hdr * [1.02, 1.15, 1.18]
display = light * (2.51 * light + .03) / (light * (2.43 * light + .59) + .14)
save(Image.fromarray((np.clip(display, 0, 1) ** .48 * 255).astype('uint8')), 'sky', 90)
for name in materials[:3]:
    save(Image.open(name + '.jpg'), name)
# Store the two tangent slopes alongside stone luminance.
rock = Image.open('rock_face_03.jpg').convert('L')
normal = Image.open('rock_normal.jpg').split()
save(Image.merge('RGB', (rock, normal[0], normal[1])), 'rock_face_03', 90)
# Three scalar detail maps share a sampler and the same mip chain.
channels = [Image.open(name + '.jpg').convert('L') for name in materials[4:]]
save(Image.merge('RGB', channels), 'village', 95)
uses = ['Bark', 'Road shoulder and gravel', 'Pasture', 'Rock cutting',
        'Pole and fence grain', 'Wall finish', 'Village paving']
credits = [credit(sky, 'Sky and sunlight')] + [credit(name, use) for name, use in zip(materials, uses)]

# Several branches overlap on each card. Keep the outer pixels clear for mipmaps.
atlas = Image.new('RGBA', (1536, 1152))
for i in range(9):
    patch = Image.new('RGBA', (384, 384))
    for j in range(5 if not i else 3):
        name = ['large_b', 'mid_b'][j % 2] if not i else 'abcd'[(i + j) % 4]
        plant = Image.open('renders/' + name + '.png').convert('RGBA')
        plant = plant.crop(plant.getbbox())
        if not i:
            plant = plant.resize((212, 212 + j * 35))
            spot = (4 + j * 37, 384 - plant.height)
        else:
            plant = plant.crop((0, 0, plant.width, int(plant.height * .76)))
            plant = plant.resize((212, 235 + 23 * j))
            plant = plant.rotate((j - 1) * (18 if i < 5 else 31), resample=Image.Resampling.BICUBIC)
            if i > 4:
                plant = plant.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            spot = (9 + 76 * j, 14 + (i * 47 + j * 17) % 78)
        patch.alpha_composite(plant, spot)
    pixels = np.array(patch)
    pixels[:, :, :3] = np.clip(pixels[:, :, :3] * ([1.57, 1.68, 1.49] if not i else [1.12, 1.28, 1.16]), 0, 255)
    atlas.paste(Image.fromarray(pixels), (i % 4 * 384, i // 4 * 384))
save(atlas, 'sprays', 91)
credits += [credit(name, 'Verge and field margins') for name in plants[2:]]
credits += [credit(plants[0], 'Grass clumps'), credit(plants[1], 'Canopy sprays')]
(out / 'credits.json').write_text(json.dumps(credits, indent=2, ensure_ascii=False) + '\n')
