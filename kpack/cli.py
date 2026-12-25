# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import argparse
import os
import re
import shutil
import sys
import time
from pathlib import Path

from kpack import __version__
from kpack.catalog import load_catalog
from kpack.emulator import choose_avd, ensure_running, follow_logs, install_and_launch, list_avds
from kpack.errors import KpackError
from kpack.generator import generate_project
from kpack.gradle import BuildRequest, build_apk
from kpack.project import DISTRIBUTION_DIRECTORY_NAME, Project, find_missing_package_hints, load_project
from kpack.config import load_config
from kpack.starter import create_app
from kpack.templates import KEYSTORE_PASSWORD_VARIABLE
from kpack.toolchain import AndroidSdk, find_android_sdk, find_java_home, read_java_version
from kpack.watcher import take_snapshot, watch_changes

INTERRUPTED_EXIT_CODE = 130


def main(arguments: list[str] | None = None) -> int:
    options = _build_parser().parse_args(arguments)
    try:
        return options.handler(options) or 0
    except KpackError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return INTERRUPTED_EXIT_CODE


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kpack", description="Write Kotlin Compose code; kpack handles the rest.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(required=True, metavar="command")

    new = commands.add_parser("new", help="create a starter app")
    new.add_argument("app", type=Path)
    new.add_argument("--id", help="application id, such as com.example.notes")
    new.set_defaults(handler=_run_new)

    packages = commands.add_parser("packages", help="list the package names app.toml accepts")
    packages.add_argument("search", nargs="?", default="")
    packages.set_defaults(handler=_run_packages)

    avds = commands.add_parser("avds", help="list installed AVDs")
    avds.set_defaults(handler=_run_avds)

    doctor = commands.add_parser("doctor", help="check the SDK, JDK and AVDs")
    doctor.set_defaults(handler=_run_doctor)

    generate = commands.add_parser("generate", help="write the full Android project")
    _add_app_argument(generate)
    generate.add_argument("-o", "--output", type=Path, help="target folder (default: <app>/.kpack/android)")
    generate.set_defaults(handler=_run_generate)

    apk = commands.add_parser("apk", help="build an APK")
    _add_app_argument(apk)
    _add_build_arguments(apk)
    apk.add_argument("-o", "--output", type=Path, help="APK path (default: <app>/dist/<name>-<version>-<variant>.apk)")
    apk.set_defaults(handler=_run_apk)

    run = commands.add_parser("run", help="build, install and start the app on an AVD")
    _add_app_argument(run)
    _add_build_arguments(run)
    _add_avd_arguments(run)
    run.set_defaults(handler=_run_run)

    watch = commands.add_parser("watch", help="run, then rebuild and reinstall on every change")
    _add_app_argument(watch)
    _add_build_arguments(watch)
    _add_avd_arguments(watch)
    watch.set_defaults(handler=_run_watch)

    logs = commands.add_parser("logs", help="follow the app's logs, or show its last crash")
    _add_app_argument(logs)
    logs.add_argument("--avd", help="AVD name")
    logs.set_defaults(handler=_run_logs)
    return parser


def _add_app_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("app", type=Path, nargs="?", default=Path("."), help="app folder (default: current)")


def _add_build_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--release", action="store_true", help="build the release variant")
    parser.add_argument("--verbose", action="store_true", help="show the full Gradle output")


def _add_avd_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--avd", help="AVD name; asks when several are possible")
    parser.add_argument("--headless", action="store_true", help="start the emulator without a window")


def _run_new(options: argparse.Namespace) -> None:
    create_app(options.app, options.id)
    print(f"Created {options.app}. Next: kpack watch {options.app}")


def _run_packages(options: argparse.Namespace) -> None:
    search = options.search.lower()
    for package in load_catalog().packages.values():
        if search in f"{package.name} {package.description}".lower():
            print(f"{package.name:<18}{package.version:<12}{package.description}")


def _run_avds(options: argparse.Namespace) -> None:
    avds = list_avds(find_android_sdk())
    if not avds:
        raise KpackError("No AVDs installed. Create one in Android Studio: Tools > Device Manager.")
    for avd in avds:
        print(f"{avd.name:<32}{f'running ({avd.serial})' if avd.is_running else 'stopped'}")


def _run_doctor(options: argparse.Namespace) -> int:
    checks = {
        "Android SDK": lambda: find_android_sdk().directory,
        "adb": lambda: find_android_sdk().adb,
        "emulator": lambda: find_android_sdk().emulator,
        "JDK": lambda: f"{read_java_version(find_java_home())} at {find_java_home()}",
        "AVDs": lambda: ", ".join(avd.name for avd in list_avds(find_android_sdk())) or "none installed",
    }
    has_failure = False
    for label, check in checks.items():
        try:
            print(f"ok       {label}: {check()}")
        except KpackError as error:
            has_failure = True
            print(f"missing  {label}: {error}")
    return 1 if has_failure else 0


def _run_generate(options: argparse.Namespace) -> None:
    project = load_project(options.app)
    _print_hints(project)
    try:
        sdk_directory = find_android_sdk().directory
    except KpackError:
        sdk_directory = None
    output_directory = generate_project(project, options.output or project.default_android_directory, sdk_directory)
    print(f"Generated {output_directory}")


def _run_apk(options: argparse.Namespace) -> None:
    project = load_project(options.app)
    built_apk = _build(project, find_android_sdk(), options)
    destination = options.output or _default_apk_path(project, options.release)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(built_apk, destination)
    print(f"APK: {destination}")


def _run_run(options: argparse.Namespace) -> None:
    sdk = find_android_sdk()
    project = load_project(options.app)
    avd = choose_avd(list_avds(sdk), options.avd)
    _deploy(project, sdk, avd.name, options)


def _run_watch(options: argparse.Namespace) -> None:
    sdk = find_android_sdk()
    app_directory = options.app.resolve()
    load_config(app_directory)
    avd = choose_avd(list_avds(sdk), options.avd)
    snapshot = take_snapshot(app_directory)
    _deploy_and_report(app_directory, sdk, avd.name, options)
    print("Watching for changes. Press Ctrl+C to stop.", flush=True)
    for changed_paths in watch_changes(app_directory, snapshot):
        print(f"\nChanged: {', '.join(str(path.relative_to(app_directory)) for path in changed_paths)}", flush=True)
        _deploy_and_report(app_directory, sdk, avd.name, options)


def _run_logs(options: argparse.Namespace) -> None:
    sdk = find_android_sdk()
    config = load_config(options.app)
    running_avds = [avd for avd in list_avds(sdk) if avd.is_running]
    if not running_avds:
        raise KpackError("No AVD is running.")
    follow_logs(sdk, choose_avd(running_avds, options.avd).serial, config.id)


def _deploy_and_report(app_directory: Path, sdk: AndroidSdk, avd_name: str, options: argparse.Namespace) -> None:
    try:
        _deploy(load_project(app_directory), sdk, avd_name, options)
    except KpackError as error:
        print(f"error: {error}", file=sys.stderr, flush=True)


def _deploy(project: Project, sdk: AndroidSdk, avd_name: str, options: argparse.Namespace) -> None:
    apk = _build(project, sdk, options)
    serial = ensure_running(sdk, avd_name, options.headless)
    install_and_launch(sdk, serial, apk, project.config.id, project.launcher_activity)
    print(f"{project.config.name} is running on {avd_name}.", flush=True)


def _build(project: Project, sdk: AndroidSdk, options: argparse.Namespace) -> Path:
    _print_hints(project)
    if options.release:
        _check_release_signing(project)
    android_directory = generate_project(project, project.default_android_directory, sdk.directory)
    print(f"Building {project.config.name}...", flush=True)
    started_at = time.monotonic()
    apk = build_apk(project, android_directory, BuildRequest(options.release, options.verbose))
    print(f"Built in {time.monotonic() - started_at:.1f}s.", flush=True)
    return apk


def _check_release_signing(project: Project) -> None:
    if not project.config.release.keystore:
        print("note: no [release] keystore set, so this APK uses the debug key and cannot go on Google Play.")
    elif not os.environ.get(KEYSTORE_PASSWORD_VARIABLE):
        raise KpackError(f"Set {KEYSTORE_PASSWORD_VARIABLE} to sign the release APK.")


def _print_hints(project: Project) -> None:
    for hint in find_missing_package_hints(project):
        print(f"hint: {hint}", flush=True)


def _default_apk_path(project: Project, is_release: bool) -> Path:
    config = project.config
    file_name = re.sub(r"[^\w.-]+", "-", config.name).strip("-") or "app"
    variant = "release" if is_release else "debug"
    return project.directory / DISTRIBUTION_DIRECTORY_NAME / f"{file_name}-{config.version}-{variant}.apk"
