# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import time
from collections.abc import Callable, Iterator
from pathlib import Path

from kpack.project import list_input_files

POLL_SECONDS = 0.4

Snapshot = dict[Path, tuple[int, int]]


def take_snapshot(app_directory: Path) -> Snapshot:
    snapshot = {}
    for path in list_input_files(app_directory):
        try:
            status = path.stat()
        except FileNotFoundError:
            continue
        snapshot[path] = (status.st_mtime_ns, status.st_size)
    return snapshot


def find_changed_paths(before: Snapshot, after: Snapshot) -> list[Path]:
    return sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))


def watch_changes(
    app_directory: Path, snapshot: Snapshot, sleep: Callable[[float], None] = time.sleep
) -> Iterator[list[Path]]:
    while True:
        sleep(POLL_SECONDS)
        latest = take_snapshot(app_directory)
        if latest == snapshot:
            continue
        latest = _wait_until_stable(app_directory, latest, sleep)
        changed_paths = find_changed_paths(snapshot, latest)
        snapshot = latest
        if changed_paths:
            yield changed_paths


def _wait_until_stable(app_directory: Path, snapshot: Snapshot, sleep: Callable[[float], None]) -> Snapshot:
    while True:
        sleep(POLL_SECONDS)
        latest = take_snapshot(app_directory)
        if latest == snapshot:
            return latest
        snapshot = latest
