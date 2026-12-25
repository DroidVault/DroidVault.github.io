# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import re

from markdown import render_code

LANGUAGE_BY_SUFFIX = {".kt": "kotlin", ".toml": "toml"}
CLOSING_CHARACTERS = ("}", ")", "]")


def render_sample(repo_root, repository_url, relative_path, names):
    path = repo_root / relative_path
    source = path.read_text(encoding="utf-8").strip()
    code = "\n\n".join(extract_declaration(source, name, relative_path) for name in names) if names else source
    app_path = relative_path.removeprefix("examples/")
    caption = f'<a href="{repository_url}/blob/main/{relative_path}">{app_path}</a>'
    return render_code(code, LANGUAGE_BY_SUFFIX[path.suffix], caption)


def extract_declaration(source, name, relative_path):
    lines = source.splitlines()
    declaration = re.compile(rf"(?:[a-z]+ )*(?:fun|class|interface|object|val|var) (?:[\w<>?]+\.)?{re.escape(name)}\b")
    start = next((index for index, line in enumerate(lines) if declaration.match(line)), None)
    if start is None:
        raise SystemExit(f"{relative_path} has no declaration named {name}")
    end = start + 1
    while end < len(lines) and belongs_to_declaration(lines[end]):
        end += 1
    while start > 0 and lines[start - 1].startswith("@"):
        start -= 1
    return "\n".join(lines[start:end]).rstrip()


def belongs_to_declaration(line):
    return not line or line.startswith((" ", *CLOSING_CHARACTERS))
