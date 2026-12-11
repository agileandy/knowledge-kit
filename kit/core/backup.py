"""Card C23 backup: make zip backups of the data folder and restore them.

A backup is backups/kit-YYYYMMDD-HHMMSS.zip. The backups folder is next to the data folder.
If two backups have the same second, the second one is kit-YYYYMMDD-HHMMSS-2.zip.
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

NAME = re.compile(r"^kit-(\d{8})-(\d{6})(?:-(\d+))?\.zip$")


class BackupError(Exception):
    """A backup cannot be made or restored."""


def backup_dir(data_dir: str | Path) -> Path:
    """The backups folder: next to the data folder."""
    return Path(data_dir).parent / "backups"


def _parse(name: str) -> tuple[datetime, int] | None:
    match = NAME.match(name)
    if not match:
        return None
    try:
        created = datetime.strptime(match[1] + match[2], "%Y%m%d%H%M%S")
    except ValueError:
        return None
    return created, int(match[3] or 1)


def _new_name(backups: Path, now: datetime) -> str:
    stem = f"kit-{now:%Y%m%d-%H%M%S}"
    name, count = f"{stem}.zip", 1
    while (backups / name).exists():
        count += 1
        name = f"{stem}-{count}.zip"
    return name


def create(data_dir: str | Path, backups_dir: str | Path, now: datetime | None = None) -> Path:
    """Write all files in the data folder to a new zip. Return the zip path."""
    data, backups = Path(data_dir), Path(backups_dir)
    backups.mkdir(parents=True, exist_ok=True)
    target = backups / _new_name(backups, now or datetime.now())
    handle, temp_path = tempfile.mkstemp(dir=backups, prefix=".", suffix=".tmp")
    os.close(handle)
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            if data.is_dir():
                for path in sorted(data.rglob("*")):
                    if path.is_file():
                        archive.write(path, path.relative_to(data).as_posix())
        os.replace(temp_path, target)
    except BaseException:
        Path(temp_path).unlink(missing_ok=True)
        raise
    return target


def list_backups(backups_dir: str | Path) -> list[dict]:
    """Return the backups, newest first. Each item has name, created and size."""
    backups = Path(backups_dir)
    if not backups.is_dir():
        return []
    found = []
    for path in backups.iterdir():
        parsed = _parse(path.name) if path.is_file() else None
        if parsed:
            found.append((parsed, {"name": path.name, "created": parsed[0], "size": path.stat().st_size}))
    found.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in found]


def exists(backups_dir: str | Path, name: str) -> bool:
    """True if `name` is a backup name (no folder part) and the file is in the backups folder."""
    return _parse(name) is not None and (Path(backups_dir) / name).is_file()


def _check_members(archive: zipfile.ZipFile) -> None:
    for member in archive.namelist():
        path = PurePosixPath(member.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts or (path.parts and ":" in path.parts[0]):
            raise BackupError(f"The backup has an unsafe file path: {member}")


def restore(
    data_dir: str | Path, backups_dir: str | Path, name: str, now: datetime | None = None
) -> Path:
    """Replace the data folder with the backup `name`.

    First, make a backup of the current data. Return the path of that backup.
    If the backup is not valid, the data folder does not change.
    """
    data, backups = Path(data_dir), Path(backups_dir)
    source = backups / name
    if not exists(backups, name):
        raise BackupError(f"There is no backup with the name {name!r}.")

    data.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=data.parent, prefix=".restore-"))
    try:
        try:
            with zipfile.ZipFile(source) as archive:
                _check_members(archive)
                archive.extractall(staging)
        except zipfile.BadZipFile as error:
            raise BackupError(f"The backup {name} is damaged: {error}") from error

        safety = create(data, backups, now=now)

        old_holder = Path(tempfile.mkdtemp(dir=data.parent, prefix=".old-"))
        old = old_holder / "data"
        try:
            if data.exists():
                os.replace(data, old)
            try:
                os.replace(staging, data)
            except BaseException:
                if old.exists():
                    os.replace(old, data)
                raise
        finally:
            shutil.rmtree(old_holder, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return safety
