"""Cuts the place that something is about out of one of the owner's photos."""
from pathlib import Path

from PIL import Image, ImageOps

from places import PRIVATE

project = Path(__file__).resolve().parent.parent
photos = PRIVATE / "photos/large"
SHARE = 0.42  # of the photo's longer side
WIDTH = 700  # of the picture, in pixels


def open_photo(time, fine=False):
    """The lens-corrected copy. `fine` gives the original with all its pixels, and so does a photo without a copy."""
    name = f"20261224_{time}.jpg"
    for folder in ([] if fine else [photos]) + [project / "photos-1614", project]:
        if (folder / name).exists():
            return ImageOps.exif_transpose(Image.open(folder / name))
    raise FileNotFoundError(name)


def close_up(photo):
    """`photo` has the time in the file name, and the place as shares of width and height. "share" cuts out more or less
    than usual, and "lighten" brings out what lies in the dark: 1 is as it is, 2 much lighter. The new picture has no metadata."""
    share = photo.get("share", SHARE)
    image = open_photo(photo["time"], fine=share < SHARE).convert("RGB")
    width = share * max(image.size)
    height = width * 0.7
    left = min(max(photo["x"] * image.width - width / 2, 0), image.width - width)
    top = min(max(photo["y"] * image.height - height / 2, 0), image.height - height)
    image = image.crop((left, top, left + width, top + height))
    image.thumbnail((WIDTH, WIDTH), Image.LANCZOS)
    if lighten := photo.get("lighten"):
        image = image.point([round(255 * (level / 255) ** (1 / lighten)) for level in range(256)] * 3)
    return image
