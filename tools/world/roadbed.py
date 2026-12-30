"""Pack the earth, loose stone, cracked mud and tosca in one sampler after pack.py."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from download import fetch

out = Path(__file__).resolve().parents[2] / 'web/public/world'
catalogue = json.loads(fetch('https://api.polyhaven.com/assets?t=textures', 'ph-textures.json').read_text())
credits = json.loads((out / 'credits.json').read_text())
atlas = Image.new('RGB', (2048, 2048))
uses = {
    'gravel_road': 'Packed earth',
    'gravelly_sand': 'Loose sand and gravel',
    'dry_ground_01': 'Dried mud',
    'stony_dirt_path': 'Stony shoulders and grader banks',
}
for i, (name, use) in enumerate(uses.items()):
    files = json.loads(fetch('https://api.polyhaven.com/files/' + name, name + '.json').read_text())

    def scan(kind):
        file = fetch(files[kind]['1k']['jpg']['url'], name + '-' + kind + '.jpg')
        return Image.open(file)

    # Centre the luminance around a common grey. Keep the sun out of the texture.
    light = np.asarray(scan('Diffuse').convert('L'), dtype=float)
    light = np.clip(128 + (light - light.mean()) * (30 / light.std()), 0, 255)
    normal = np.asarray(scan('nor_gl'))
    values = np.dstack([light, normal[:, :, :2]]).astype('uint8')
    # A repeating border keeps neighbouring scans out of the mip levels used near the car.
    size = 992
    tile = Image.fromarray(values).resize((size, size), Image.Resampling.LANCZOS)
    padded = np.pad(np.asarray(tile), ((16, 16), (16, 16), (0, 0)), mode='wrap')
    atlas.paste(Image.fromarray(padded), ((i % 2) * 1024, (1 - i // 2) * 1024))
    source = catalogue[name]
    url = 'https://polyhaven.com/a/' + name
    credits = [credit for credit in credits if credit['from'] != url]
    credits.append({'name': source['name'], 'by': ', '.join(source['authors']), 'from': url,
                    'licence': 'CC0', 'used for': use})

atlas.save(out / 'gravel_road.webp', quality=91, method=6)
(out / 'credits.json').write_text(json.dumps(credits, indent=2, ensure_ascii=False) + '\n')
