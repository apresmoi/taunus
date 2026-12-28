"""Build with tools/heavy blender -b --python-exit-code 1 --python <this file>."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measurements as M

sys.path.insert(0, str(M.COUPE))
import shell

coupe_half_width = shell.half_width
shell.half_width = lambda z: coupe_half_width(z) - M.REAR_WIDTH_REDUCTION * shell.smooth_step((-z - .55) / .5)

import build_body as exporter
import saloon

exporter.main(HERE / "saloon.glb", saloon.build, saloon.metadata, 300_000)
