# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from kpack.catalog import suggest_similar
from kpack.errors import KpackError

CONFIG_FILE_NAME = "app.toml"
LOWEST_SUPPORTED_MIN_SDK = 26
DEFAULT_TARGET_SDK = 36
APPLICATION_ID_PATTERN = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+")
VERSION_PATTERN = re.compile(r"[0-9A-Za-z][0-9A-Za-z.+_-]*")
PACKAGE_REQUEST_PATTERN = re.compile(r"[a-z0-9_-]+(@[0-9A-Za-z.+_-]+)?")
DEPENDENCY_PATTERN = re.compile(r"[\w.-]+:[\w.-]+:[\w.+-]+")
PERMISSION_PATTERN = re.compile(r"[A-Za-z][\w.]*")
IDENTIFIER_PATTERN = re.compile(r"[A-Za-z_]\w*")
RESERVED_WORDS = frozenset(
    "abstract as assert boolean break byte case catch char class const continue default do double else enum "
    "extends false final finally float for fun goto if implements import in instanceof int interface is long "
    "native new null object package private protected public return short static strictfp super switch "
    "synchronized this throw throws transient true try typealias typeof val var void volatile when while".split()
)


@dataclass(frozen=True)
class ReleaseConfig:
    minify: bool = False
    keystore: str | None = None
    key_alias: str | None = None


@dataclass(frozen=True)
class AppConfig:
    name: str
    id: str
    version: str = "1.0.0"
    version_code: int = 1
    min_sdk: int = LOWEST_SUPPORTED_MIN_SDK
    target_sdk: int = DEFAULT_TARGET_SDK
    entry: str = "App"
    packages: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)
    release: ReleaseConfig = ReleaseConfig()


FIELD_TYPES = {
    "name": str,
    "id": str,
    "version": str,
    "version_code": int,
    "min_sdk": int,
    "target_sdk": int,
    "entry": str,
    "packages": list,
    "dependencies": list,
    "permissions": list,
    "metadata": dict,
    "release": dict,
}
RELEASE_FIELD_TYPES = {"minify": bool, "keystore": str, "key_alias": str}
TYPE_LABELS = {str: "text", int: "a whole number", bool: "true or false", list: "a list of text", dict: "a table"}


def load_config(app_directory: Path) -> AppConfig:
    config_file = app_directory / CONFIG_FILE_NAME
    if not config_file.is_file():
        raise KpackError(f"No {CONFIG_FILE_NAME} in {app_directory}. Run 'kpack new <folder>' to create an app.")
    try:
        values = tomllib.loads(config_file.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise KpackError(f"{config_file}: {error}") from error
    return parse_config(values, app_directory)


def parse_config(values: dict, app_directory: Path) -> AppConfig:
    _check_fields(values, FIELD_TYPES)
    for required_key in ("name", "id"):
        if not values.get(required_key):
            raise KpackError(f"{CONFIG_FILE_NAME} needs '{required_key}'.")
    release_values = values.get("release", {})
    _check_fields(release_values, RELEASE_FIELD_TYPES, prefix="release.")
    normalized = {key: tuple(value) if isinstance(value, list) else value for key, value in values.items()}
    config = AppConfig(**{**normalized, "release": ReleaseConfig(**release_values)})
    _check_values(config, app_directory)
    return config


def _check_fields(values: dict, field_types: dict[str, type], prefix: str = "") -> None:
    for key, value in values.items():
        if key not in field_types:
            hint = suggest_similar(key, field_types)
            raise KpackError(f"{CONFIG_FILE_NAME}: unknown setting '{prefix}{key}'.{hint}")
        expected_type = field_types[key]
        has_expected_type = type(value) is expected_type
        has_text_items = expected_type is not list or not has_expected_type or all(isinstance(item, str) for item in value)
        if not has_expected_type or not has_text_items:
            raise KpackError(f"{CONFIG_FILE_NAME}: '{prefix}{key}' must be {TYPE_LABELS[expected_type]}.")


def _check_values(config: AppConfig, app_directory: Path) -> None:
    has_reserved_word = bool(RESERVED_WORDS.intersection(config.id.split(".")))
    if not APPLICATION_ID_PATTERN.fullmatch(config.id) or has_reserved_word:
        raise KpackError(f"{CONFIG_FILE_NAME}: id '{config.id}' must look like com.example.notes, without Kotlin keywords.")
    if config.min_sdk < LOWEST_SUPPORTED_MIN_SDK:
        raise KpackError(f"{CONFIG_FILE_NAME}: min_sdk must be {LOWEST_SUPPORTED_MIN_SDK} or higher.")
    if config.target_sdk < config.min_sdk:
        raise KpackError(f"{CONFIG_FILE_NAME}: target_sdk must not be lower than min_sdk.")
    if config.version_code < 1:
        raise KpackError(f"{CONFIG_FILE_NAME}: version_code must be 1 or higher.")
    _check_pattern("version", (config.version,), VERSION_PATTERN, "1.0.0")
    _check_pattern("entry", (config.entry,), IDENTIFIER_PATTERN, "App")
    _check_pattern("packages", config.packages, PACKAGE_REQUEST_PATTERN, "room or room@2.8.5")
    _check_pattern("dependencies", config.dependencies, DEPENDENCY_PATTERN, "group:artifact:version")
    _check_pattern("permissions", config.permissions, PERMISSION_PATTERN, "camera or android.permission.CAMERA")
    if not all(isinstance(value, str) for value in config.metadata.values()):
        raise KpackError(f"{CONFIG_FILE_NAME}: every [metadata] value must be text; quote names that contain dots.")
    _check_signing(config.release, app_directory)


def _check_pattern(key: str, values: tuple[str, ...], pattern: re.Pattern, example: str) -> None:
    for value in values:
        if not pattern.fullmatch(value):
            raise KpackError(f"{CONFIG_FILE_NAME}: '{value}' is not valid in '{key}'. Expected something like {example}.")


def _check_signing(release: ReleaseConfig, app_directory: Path) -> None:
    if bool(release.keystore) != bool(release.key_alias):
        raise KpackError(f"{CONFIG_FILE_NAME}: [release] needs both 'keystore' and 'key_alias', or neither.")
    if release.keystore and not (app_directory / release.keystore).is_file():
        raise KpackError(f"{CONFIG_FILE_NAME}: keystore {app_directory / release.keystore} does not exist.")
