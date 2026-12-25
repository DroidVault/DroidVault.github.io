# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import os
from dataclasses import dataclass
from pathlib import Path

from kpack.catalog import Catalog, Package, load_catalog, resolve_packages
from kpack.config import CONFIG_FILE_NAME, AppConfig, load_config
from kpack.errors import KpackError
from kpack.kotlin_source import KotlinFile, parse_kotlin

WORK_DIRECTORY_NAME = ".kpack"
GENERATED_MARKER_NAME = ".kpack-generated"
DISTRIBUTION_DIRECTORY_NAME = "dist"
ICON_FILE_NAME = "icon.png"
MAIN_ACTIVITY_NAME = "MainActivity"
HILT_APPLICATION_NAME = "MainApplication"


@dataclass(frozen=True)
class SourceFile:
    relative_path: Path
    text: str
    kotlin: KotlinFile


@dataclass(frozen=True)
class Project:
    directory: Path
    source_directory: Path
    config: AppConfig
    catalog: Catalog
    packages: tuple[Package, ...]
    sources: tuple[SourceFile, ...]
    launcher_activity: str
    other_activities: tuple[str, ...]
    entry_import: str | None
    application_class: str | None
    generates_application: bool

    @property
    def generates_activity(self) -> bool:
        return self.entry_import is not None

    @property
    def default_android_directory(self) -> Path:
        return self.directory / WORK_DIRECTORY_NAME / "android"

    def has_package(self, name: str) -> bool:
        return any(package.name == name for package in self.packages)


def load_project(app_directory: Path) -> Project:
    app_directory = app_directory.resolve()
    config = load_config(app_directory)
    catalog = load_catalog()
    packages = tuple(resolve_packages(catalog, config.packages))
    source_directory = find_source_directory(app_directory)
    sources = _read_sources(source_directory, config.id)
    activities = _qualified_names(sources, "activities")
    entry_import = _find_entry_import(sources, activities, config.entry)
    launcher = _choose_launcher(activities, entry_import, config)
    applications = _qualified_names(sources, "applications")
    generates_application = not applications and any(package.name == "hilt" for package in packages)
    generated_application = f"{config.id}.{HILT_APPLICATION_NAME}" if generates_application else None
    return Project(
        directory=app_directory,
        source_directory=source_directory,
        config=config,
        catalog=catalog,
        packages=packages,
        sources=sources,
        launcher_activity=launcher,
        other_activities=tuple(name for name in activities if name != launcher),
        entry_import=entry_import,
        application_class=applications[0] if applications else generated_application,
        generates_application=generates_application,
    )


def find_source_directory(app_directory: Path) -> Path:
    nested_directory = app_directory / "src"
    return nested_directory if nested_directory.is_dir() else app_directory


def list_input_files(app_directory: Path) -> list[Path]:
    single_files = [app_directory / CONFIG_FILE_NAME, app_directory / ICON_FILE_NAME]
    return [
        *(path for path in single_files if path.is_file()),
        *list_files(app_directory / "res"),
        *list_files(app_directory / "assets"),
        *_list_kotlin_files(find_source_directory(app_directory)),
    ]


def list_files(directory: Path) -> list[Path]:
    found_files = []
    for parent, directory_names, file_names in os.walk(directory):
        if GENERATED_MARKER_NAME in file_names:
            directory_names.clear()
            continue
        directory_names[:] = sorted(name for name in directory_names if not name.startswith("."))
        found_files += [Path(parent) / name for name in sorted(file_names) if not name.startswith(".")]
    return found_files


def find_missing_package_hints(project: Project) -> list[str]:
    available_imports = {prefix for package in project.packages for prefix in package.imports}
    declared_groups = {dependency.split(":")[0] for dependency in project.config.dependencies}
    used_imports = {name for source in project.sources for name in source.kotlin.imports}
    hints = []
    for package in project.catalog.packages.values():
        missing_prefixes = [prefix for prefix in package.imports if prefix not in available_imports]
        is_declared_manually = any(item.split(":")[0] in declared_groups for item in package.implementation)
        is_used = any(_is_within(name, prefix) for name in used_imports for prefix in missing_prefixes)
        if is_used and not is_declared_manually:
            hints.append(f"Your code imports {missing_prefixes[0]}. Add \"{package.name}\" to packages in {CONFIG_FILE_NAME}.")
    return hints


def _is_within(import_name: str, prefix: str) -> bool:
    return import_name == prefix or import_name.startswith(f"{prefix}.")


def _list_kotlin_files(source_directory: Path) -> list[Path]:
    return [path for path in list_files(source_directory) if path.suffix == ".kt"]


def _read_sources(source_directory: Path, default_package: str) -> tuple[SourceFile, ...]:
    sources = []
    for path in _list_kotlin_files(source_directory):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as error:
            raise KpackError(f"{path} is not UTF-8 text.") from error
        sources.append(SourceFile(path.relative_to(source_directory), text, parse_kotlin(text, default_package)))
    if not sources:
        raise KpackError(f"No .kt files found in {source_directory}.")
    return tuple(sources)


def _qualified_names(sources: tuple[SourceFile, ...], kind: str) -> list[str]:
    return [f"{source.kotlin.package}.{name}" for source in sources for name in getattr(source.kotlin, kind)]


def _find_entry_import(sources: tuple[SourceFile, ...], activities: list[str], entry: str) -> str | None:
    has_main_activity = any(name.endswith(f".{MAIN_ACTIVITY_NAME}") for name in activities)
    if has_main_activity:
        return None
    return next((name for name in _qualified_names(sources, "composables") if name.endswith(f".{entry}")), None)


def _choose_launcher(activities: list[str], entry_import: str | None, config: AppConfig) -> str:
    if entry_import:
        return f"{config.id}.{MAIN_ACTIVITY_NAME}"
    main_activity = next((name for name in activities if name.endswith(f".{MAIN_ACTIVITY_NAME}")), None)
    if main_activity:
        return main_activity
    if len(activities) == 1:
        return activities[0]
    raise KpackError(
        f"No starting point found. Add '@Composable fun {config.entry}()' or a class named {MAIN_ACTIVITY_NAME}."
    )
