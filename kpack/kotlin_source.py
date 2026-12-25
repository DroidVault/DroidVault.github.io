# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import re
from dataclasses import dataclass

ANNOTATION = r"@[\w.]+(?:\((?:[^()]|\([^()]*\))*\))?"
FILE_HEADER_PATTERN = re.compile(
    r"\A(?:\s+|//[^\n]*|/\*[\s\S]*?\*/|@file:\s*(?:\[[^\]]*\]|[\w.]+(?:\((?:[^()]|\([^()]*\))*\))?))*"
)
PACKAGE_PATTERN = re.compile(r"package\s+([\w.`]+)")
IMPORT_PATTERN = re.compile(r"(?:^|;)\s*import\s+([\w.`]+)", re.MULTILINE)
STRING_OR_COMMENT_PATTERN = re.compile(
    r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|//[^\n]*|/\*[\s\S]*?\*/'
)
COMPOSABLE_PATTERN = re.compile(rf"@Composable\b(?:\s+|{ANNOTATION}|public\b|internal\b)*fun\s+(\w+)\s*\(")
CLASS_WITH_SUPERCLASS_PATTERN = re.compile(
    r"(abstract\s+)?\bclass\s+(\w+)\s*(?:\([^()]*\))?\s*:\s*(?:[\w.<>]+\s*,\s*)*([\w.]+)\s*\("
)


@dataclass(frozen=True)
class KotlinFile:
    package: str
    imports: tuple[str, ...]
    composables: tuple[str, ...]
    activities: tuple[str, ...]
    applications: tuple[str, ...]


def parse_kotlin(source: str, default_package: str) -> KotlinFile:
    code = STRING_OR_COMMENT_PATTERN.sub(_blank_string_or_drop_comment, source)
    classes = [
        (class_name, superclass)
        for abstract_modifier, class_name, superclass in CLASS_WITH_SUPERCLASS_PATTERN.findall(code)
        if not abstract_modifier
    ]
    return KotlinFile(
        package=_declared_package(source) or default_package,
        imports=tuple(IMPORT_PATTERN.findall(code)),
        composables=tuple(COMPOSABLE_PATTERN.findall(code)),
        activities=tuple(name for name, superclass in classes if superclass.endswith("Activity")),
        applications=tuple(name for name, superclass in classes if superclass.split(".")[-1] == "Application"),
    )


def ensure_package(source: str, default_package: str) -> str:
    if _declared_package(source):
        return source
    header_end = FILE_HEADER_PATTERN.match(source).end()
    return f"{source[:header_end]}package {default_package}; {source[header_end:]}"


def _declared_package(source: str) -> str | None:
    header_end = FILE_HEADER_PATTERN.match(source).end()
    declaration = PACKAGE_PATTERN.match(source, header_end)
    return declaration.group(1) if declaration else None


def _blank_string_or_drop_comment(match: re.Match) -> str:
    return " " if match.group().startswith("/") else '""'
