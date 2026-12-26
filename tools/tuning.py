"""Check the engine tuning data for the website. Run python3 tools/tuning.py."""

import shutil
import subprocess
import sys
from pathlib import Path

from places import PUBLISHED

project = Path(__file__).resolve().parent.parent
source = project / "docs/tuning"
target = PUBLISHED / "tuning"

subprocess.run([sys.executable, source / "check.py"], check=True)
target.mkdir(parents=True, exist_ok=True)
for name in ("program.json", "tools.json"):
    shutil.copyfile(source / name, target / name)
