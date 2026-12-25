#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import hashlib
import io
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGE_DIRECTORY = REPO_ROOT / "kpack"
ENTRY_POINT = Path(__file__).with_name("single_file_main.py")
SINGLE_FILE = REPO_ROOT / "kpack.pyz"
CHECKSUM_FILE = REPO_ROOT / "kpack.pyz.sha256"
SHEBANG = b"#!/usr/bin/env python3\n"
FIXED_TIMESTAMP = (2026, 1, 1, 0, 0, 0)
EXECUTABLE_MODE = 0o755


def build_single_file():
    content = SHEBANG + render_archive()
    SINGLE_FILE.write_bytes(content)
    SINGLE_FILE.chmod(EXECUTABLE_MODE)
    checksum = hashlib.sha256(content).hexdigest()
    CHECKSUM_FILE.write_text(f"{checksum}  {SINGLE_FILE.name}\n")
    print(f"built {SINGLE_FILE.name}, {len(content) // 1024} KB, sha256 {checksum}")


def render_archive():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        add_file(archive, "__main__.py", ENTRY_POINT)
        add_file(archive, "LICENSE", REPO_ROOT / "LICENSE")
        add_file(archive, "NOTICE", REPO_ROOT / "NOTICE")
        for path in list_package_files():
            add_file(archive, path.relative_to(REPO_ROOT).as_posix(), path)
    return buffer.getvalue()


def list_package_files():
    return sorted(
        path
        for path in PACKAGE_DIRECTORY.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and not path.name.startswith(".")
    )


def add_file(archive, name, source):
    entry = zipfile.ZipInfo(name, FIXED_TIMESTAMP)
    entry.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(entry, source.read_bytes())


if __name__ == "__main__":
    build_single_file()
