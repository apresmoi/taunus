"""Where things are. The tools work on one car at a time: the one that the variable CAR names, or else the first."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAR = os.environ.get("CAR", "1983-gt-coupe")
HERE = ROOT / "cars" / CAR
MINE = HERE / "mine"  # what is about the owner's own car and not about any Taunus. A Git repository of its own, which stays here
MODELS = HERE / "models"
PAINT = HERE / "paint"
NOISE = MINE / "noise"
DOCS = ROOT / "docs"  # Ford's books
ORIGINALS = ROOT  # first photos and videos
MORE_PHOTOS = ROOT / "photos-1614"  # second set of photos
FLAT = ROOT / "photos-flat"  # photos without light and shade
AUDIO = ROOT / "audio"  # original recordings
RESULTS = ROOT / "model"  # photo reconstruction and noise analysis
ABOUT = HERE / "car.json"  # what this car is: its year, engine, trim and so on
PUBLISHED = ROOT / "web/public/cars" / CAR  # what the website shows of this car
PRIVATE = PUBLISHED / "private"  # what only its owner's copy of the website shows. Git ignores it
BOOKS = ROOT / "web/public/books"  # the pages of the scanned books. Git ignores them too


def model_of(group):
    """The .glb file with a group of the car's parts."""
    return next((MODELS / group).glob("*.glb"))
