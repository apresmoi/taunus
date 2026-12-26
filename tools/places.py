"""Where things are. The tools work on one car at a time: the one that the variable CAR names, or else the first."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAR = os.environ.get("CAR", "1983-gt-coupe")
ABOUT = ROOT / "cars" / CAR / "car.json"  # what this car is: its year, engine, trim and so on
PUBLISHED = ROOT / "web/public/cars" / CAR  # what the website shows of this car
PRIVATE = PUBLISHED / "private"  # what only its owner's copy of the website shows. Git ignores it
BOOKS = ROOT / "web/public/books"  # the pages of the scanned books. Git ignores them too
