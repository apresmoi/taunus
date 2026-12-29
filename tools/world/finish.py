"""Compress the four elevations and assemble a repeating strip of distant windbreaks."""
from pathlib import Path
from random import Random
from math import sin, tau
from PIL import Image, ImageEnhance

out = Path(__file__).resolve().parents[2] / 'web/public/world'
atlas = Image.open('portraits.png')
atlas.save(out / 'portraits.webp', quality=86, method=5)
trees = []
for i in range(48):
    x, y = i % 8 * 256, i // 8 * 256
    tree = atlas.crop((x, y, x + 256, y + 256))
    trees.append(tree.crop(tree.getbbox()))

random = Random(983)
belt = Image.new('RGBA', (4096, 128))
for layer in range(3):
    x = 0
    while x < belt.width:
        phase = x / belt.width * tau
        height = 47 + 16 * sin(phase * 11) + 23 * sin(phase * 3 + layer) + 7 * sin(phase * 27)
        height = int(max(21, height * random.uniform(.72, 1.24)))
        tree = random.choice(trees)
        width = int(tree.width * height / tree.height)
        tree = tree.resize((width, height), Image.Resampling.LANCZOS)
        tree = ImageEnhance.Brightness(tree).enhance(random.uniform(.68, 1.32))
        for offset in [x, x - belt.width]:
            belt.alpha_composite(tree, (offset, 128 - int(height * .88)))
        x += max(4, int(width * random.uniform(.45, .8)))
belt.save(out / 'windbreak.webp', quality=88)
