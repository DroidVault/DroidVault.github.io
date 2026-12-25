# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import difflib
import tomllib
from dataclasses import dataclass, replace
from importlib.resources import files

from kpack.errors import KpackError

CATALOG_FILE = files("kpack") / "catalog.toml"
COORDINATE_PARTS_WITH_VERSION = 3


@dataclass(frozen=True)
class GradlePlugin:
    id: str
    version: str


@dataclass(frozen=True)
class Toolchain:
    android_gradle_plugin: str
    kotlin: str
    compile_sdk: int
    compile_sdk_minor: int


@dataclass(frozen=True)
class Package:
    name: str
    description: str
    docs: str
    version: str
    implementation: tuple[str, ...]
    ksp: tuple[str, ...] = ()
    plugins: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()
    imports: tuple[str, ...] = ()


@dataclass(frozen=True)
class Catalog:
    toolchain: Toolchain
    plugins: dict[str, GradlePlugin]
    base_platform: str
    base_implementation: tuple[str, ...]
    base_debug: tuple[str, ...]
    packages: dict[str, Package]


def load_catalog() -> Catalog:
    data = tomllib.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    return Catalog(
        toolchain=Toolchain(**data["toolchain"]),
        plugins={name: GradlePlugin(**fields) for name, fields in data["plugins"].items()},
        base_platform=data["base"]["platform"],
        base_implementation=tuple(data["base"]["implementation"]),
        base_debug=tuple(data["base"]["debug"]),
        packages={name: _parse_package(name, fields) for name, fields in data["packages"].items()},
    )


def resolve_packages(catalog: Catalog, requests: tuple[str, ...]) -> list[Package]:
    requested = [_find_requested_package(catalog, request) for request in requests]
    resolved = {package.name: package for package in requested}
    pending = list(requested)
    while pending:
        for required_name in pending.pop().requires:
            if required_name not in resolved:
                resolved[required_name] = catalog.packages[required_name]
                pending.append(resolved[required_name])
    return list(resolved.values())


def versioned_coordinate(coordinate: str, version: str) -> str:
    if len(coordinate.split(":")) == COORDINATE_PARTS_WITH_VERSION:
        return coordinate
    return f"{coordinate}:{version}"


def suggest_similar(name: str, known_names) -> str:
    matches = difflib.get_close_matches(name, list(known_names), n=1)
    return f" Did you mean '{matches[0]}'?" if matches else ""


def _find_requested_package(catalog: Catalog, request: str) -> Package:
    name, _, version = request.partition("@")
    if name not in catalog.packages:
        hint = suggest_similar(name, catalog.packages)
        raise KpackError(f"Unknown package '{name}'.{hint} Run 'kpack packages' to list them.")
    package = catalog.packages[name]
    return replace(package, version=version) if version else package


def _parse_package(name: str, fields: dict) -> Package:
    values = {key: tuple(value) if isinstance(value, list) else value for key, value in fields.items()}
    return Package(name=name, **values)
