# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import os
from importlib.resources import files
from pathlib import Path

from kpack import templates
from kpack.errors import KpackError
from kpack.kotlin_source import ensure_package
from kpack.project import GENERATED_MARKER_NAME, ICON_FILE_NAME, WORK_DIRECTORY_NAME, Project, list_files

WRAPPER_FILES = (
    "gradlew",
    "gradlew.bat",
    "gradle/wrapper/gradle-wrapper.jar",
    "gradle/wrapper/gradle-wrapper.properties",
)
MAIN_SOURCE_SET = Path("app/src/main")
KOTLIN_DIRECTORY = MAIN_SOURCE_SET / "kotlin"
RESOURCE_DIRECTORY = MAIN_SOURCE_SET / "res"
ASSET_DIRECTORY = MAIN_SOURCE_SET / "assets"
EXECUTABLE_MODE = 0o755


def generate_project(project: Project, output_directory: Path, sdk_directory: Path | None) -> Path:
    output_directory = output_directory.resolve()
    previous_files = _read_generated_file_list(output_directory)
    contents = _render_files(project, sdk_directory)
    _write_work_directory_ignore(project, output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    _write_if_changed(output_directory / GENERATED_MARKER_NAME, _format_file_list(previous_files | contents.keys()))
    for relative_path, content in contents.items():
        _write_if_changed(output_directory / relative_path, content)
    for stale_path in previous_files - contents.keys():
        (output_directory / stale_path).unlink(missing_ok=True)
    _write_if_changed(output_directory / GENERATED_MARKER_NAME, _format_file_list(contents.keys()))
    (output_directory / "gradlew").chmod(EXECUTABLE_MODE)
    return output_directory


def _render_files(project: Project, sdk_directory: Path | None) -> dict[str, bytes]:
    texts = {
        Path("settings.gradle.kts"): templates.render_settings(project.config),
        Path("build.gradle.kts"): templates.render_root_build(project),
        Path("gradle.properties"): templates.GRADLE_PROPERTIES,
        Path(".gitignore"): ".gradle/\n.kotlin/\nbuild/\nlocal.properties\n",
        Path("app/build.gradle.kts"): templates.render_app_build(project),
        MAIN_SOURCE_SET / "AndroidManifest.xml": templates.render_manifest(project),
        RESOURCE_DIRECTORY / "values/kpack_theme.xml": templates.THEME_XML,
    }
    if sdk_directory:
        texts[Path("local.properties")] = f"sdk.dir={_escape_property(sdk_directory.as_posix())}\n"
    contents = {path: text.encode("utf-8") for path, text in texts.items()}
    contents.update(_render_kotlin(project))
    contents.update(_render_icon(project))
    contents.update(_copy_tree(project.directory / "res", RESOURCE_DIRECTORY))
    contents.update(_copy_tree(project.directory / "assets", ASSET_DIRECTORY))
    contents.update(_read_wrapper())
    return {path.as_posix(): content for path, content in contents.items()}


def _render_kotlin(project: Project) -> dict[Path, bytes]:
    kotlin_files = {
        KOTLIN_DIRECTORY / source.relative_path: ensure_package(source.text, project.config.id).encode("utf-8")
        for source in project.sources
    }
    generated_directory = KOTLIN_DIRECTORY / "kpack_generated"
    if project.generates_activity:
        kotlin_files[generated_directory / "MainActivity.kt"] = templates.render_main_activity(project).encode("utf-8")
    if project.generates_application:
        kotlin_files[generated_directory / "MainApplication.kt"] = templates.render_hilt_application(project).encode("utf-8")
    return kotlin_files


def _render_icon(project: Project) -> dict[Path, bytes]:
    has_custom_launcher_icon = any((project.directory / "res").glob("mipmap*/ic_launcher.*"))
    if has_custom_launcher_icon:
        return {}
    icon_image = project.directory / ICON_FILE_NAME
    has_icon_image = icon_image.is_file()
    foreground = templates.PNG_ICON_FOREGROUND_XML if has_icon_image else templates.DEFAULT_ICON_FOREGROUND_XML
    icon_files = {
        RESOURCE_DIRECTORY / "values/kpack_icon.xml": templates.ICON_BACKGROUND_XML.encode("utf-8"),
        RESOURCE_DIRECTORY / "drawable/kpack_icon_foreground.xml": foreground.encode("utf-8"),
        RESOURCE_DIRECTORY / "mipmap-anydpi/ic_launcher.xml": templates.ADAPTIVE_ICON_XML.encode("utf-8"),
    }
    if has_icon_image:
        icon_files[RESOURCE_DIRECTORY / "drawable-nodpi/kpack_icon_image.png"] = icon_image.read_bytes()
    return icon_files


def _read_wrapper() -> dict[Path, bytes]:
    wrapper_directory = files("kpack") / "wrapper"
    return {Path(name): wrapper_directory.joinpath(*name.split("/")).read_bytes() for name in WRAPPER_FILES}


def _copy_tree(source_directory: Path, destination: Path) -> dict[Path, bytes]:
    return {
        destination / path.relative_to(source_directory): path.read_bytes() for path in list_files(source_directory)
    }


def _read_generated_file_list(output_directory: Path) -> set[str]:
    if output_directory.exists() and not output_directory.is_dir():
        raise KpackError(f"{output_directory} is a file, not a folder.")
    marker = output_directory / GENERATED_MARKER_NAME
    if marker.is_file():
        return set(marker.read_text(encoding="utf-8").splitlines())
    if output_directory.is_dir() and any(output_directory.iterdir()):
        raise KpackError(f"{output_directory} is not empty and was not created by kpack. Choose another folder.")
    return set()


def _format_file_list(relative_paths) -> bytes:
    return ("\n".join(sorted(relative_paths)) + "\n").encode("utf-8")


def _write_work_directory_ignore(project: Project, output_directory: Path) -> None:
    work_directory = project.directory / WORK_DIRECTORY_NAME
    if output_directory.is_relative_to(work_directory):
        work_directory.mkdir(exist_ok=True)
        _write_if_changed(work_directory / ".gitignore", b"*\n")


def _write_if_changed(path: Path, content: bytes) -> None:
    if path.is_file() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f"{path.name}.kpack-tmp")
    temporary_path.write_bytes(content)
    os.replace(temporary_path, path)


def _escape_property(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:")
