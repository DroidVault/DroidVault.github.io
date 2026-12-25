# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import os
import sys

OLDEST_PYTHON = (3, 11)
NEWER_PYTHON_NAMES = ["python3.14", "python3.13", "python3.12", "python3.11"]


def find_newer_python():
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        for name in NEWER_PYTHON_NAMES:
            candidate = os.path.join(directory, name)
            if os.access(candidate, os.X_OK):
                return candidate
    return None


def restart_with_newer_python():
    newer_python = find_newer_python()
    if newer_python is None:
        sys.exit(
            "kpack needs Python 3.11 or newer, and this is Python %d.%d.\n"
            "Get a current version from https://www.python.org/downloads/" % sys.version_info[:2]
        )
    os.execv(newer_python, [newer_python] + sys.argv)


if sys.version_info < OLDEST_PYTHON:
    restart_with_newer_python()

from kpack.cli import main

sys.exit(main())
