"""Load and save JSON data files in the data folder.

Each feature keeps its data in its own file: data/<name>.json.
"""

from __future__ import annotations

import copy
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def load(data_dir: str | Path, name: str, default: Any) -> Any:
    """Return the data in data/<name>.json, or a copy of default if the file is missing."""
    path = Path(data_dir) / f"{name}.json"
    if not path.is_file():
        return copy.deepcopy(default)
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def save(data_dir: str | Path, name: str, data: Any) -> None:
    """Write data to data/<name>.json. A failed write does not damage the old file."""
    folder = Path(data_dir)
    folder.mkdir(parents=True, exist_ok=True)
    handle, temp_path = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
        os.replace(temp_path, folder / f"{name}.json")
    except BaseException:
        Path(temp_path).unlink(missing_ok=True)
        raise
