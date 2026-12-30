# The pictures of the road at half the size for phones, which would halve them anyway: python3 halve.py
# Run it after everything that writes to web/public/world.
from pathlib import Path
import numpy as np
from PIL import Image

out = Path(__file__).resolve().parents[2] / 'web/public/world'
half = out / 'half'
half.mkdir(exist_ok=True)


def shrink(image, size):
    if image.mode == 'RGB':
        return image.resize(size, Image.BOX)
    planes = [plane.resize(size, Image.BOX) for plane in image.split()]
    return Image.merge('RGBA', planes)


# A leaf keeps its own colour at the edge, and what lies under the clear part keeps the colour that was painted there.
def cut(image, size):
    whole = np.asarray(image, dtype=float)
    cover = whole[..., 3:] / 255
    seen = Image.fromarray((whole[..., :3] * cover).round().astype('uint8')).resize(size, Image.BOX)
    small = np.asarray(shrink(image, size), dtype=float)
    share = small[..., 3:] / 255
    small[..., :3] = np.where(share > .02, np.asarray(seen, dtype=float) / np.maximum(share, .02), small[..., :3])
    return Image.fromarray(small.clip(0, 255).round().astype('uint8'))


for name, quality in {'sky': 84, 'trunks-small': 82, 'gravel_road': 80, 'sparse_grass': 80, 'rock_face_03': 80,
                      'sprays': 85, 'village': 84, 'meadow': 74, 'farm_soil': 80}.items():
    with Image.open(out / (name + '.webp')) as image:
        size = (image.width // 2, image.height // 2)
        # The fourth channel of the soil is not a cover but how high each grain stands
        small = cut(image, size) if name in ('sprays', 'meadow') else shrink(image, size)
        alpha = {'alpha_quality': 60 if name == 'farm_soil' else 75} if small.mode == 'RGBA' else {}
        small.save(half / (name + '.webp'), quality=quality, method=6, **alpha)
