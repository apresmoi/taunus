"""Pack the tarmac that tarmac.mjs draws. The four channels of its stones and the two of its cracks lie side by side in one
grey picture, three in a row. In the colours of a picture their finest detail would be lost."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

here = Path(__file__).parent
out = here.parents[1] / 'web/public/world'
with tempfile.TemporaryDirectory() as folder:
    subprocess.run(['node', here / 'tarmac.mjs', folder], check=True)
    for size in (256, 512):
        planes = np.fromfile(Path(folder) / f'asphalt-{size}.raw', dtype='uint8').reshape(6, size, size)
        sheet = np.vstack([np.hstack(planes[:3]), np.hstack(planes[3:])])
        Image.fromarray(np.dstack([sheet] * 3)).save(out / f'asphalt-{size}.webp', quality=82, method=6)
