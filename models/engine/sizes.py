"""The sizes of dimensions.json as plain numbers: S.crankshaft.main_journal is 60.92."""
import json
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
TABLE = json.loads((HERE / "dimensions.json").read_text())
S = SimpleNamespace(**{group: SimpleNamespace(**{name: entry["value"] for name, entry in entries.items()})
                       for group, entries in TABLE.items()})


def source(group, name):
    return TABLE[group][name]["source"]
