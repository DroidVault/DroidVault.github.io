# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from kpack.errors import KpackError

OLDEST_JAVA = 17
NEWEST_JAVA = 25
IS_WINDOWS = os.name == "nt"
EXECUTABLE_SUFFIX = ".exe" if IS_WINDOWS else ""
JAVA_VERSION_PATTERN = re.compile(r'^JAVA_VERSION="(\d+)', re.MULTILINE)


@dataclass(frozen=True)
class AndroidSdk:
    directory: Path

    @property
    def adb(self) -> Path:
        return self._tool("platform-tools", "adb")

    @property
    def emulator(self) -> Path:
        return self._tool("emulator", "emulator")

    def _tool(self, component: str, name: str) -> Path:
        path = self.directory / component / f"{name}{EXECUTABLE_SUFFIX}"
        if not path.is_file():
            raise KpackError(f"{path} is missing. Install '{component}' from the Android Studio SDK Manager.")
        return path


def find_android_sdk() -> AndroidSdk:
    home = Path.home()
    candidates = [
        os.environ.get("ANDROID_HOME"),
        os.environ.get("ANDROID_SDK_ROOT"),
        home / "Library/Android/sdk",
        home / "Android/Sdk",
        home / "AppData/Local/Android/Sdk",
    ]
    directory = next((Path(item) for item in candidates if item and (Path(item) / "platform-tools").is_dir()), None)
    if not directory:
        raise KpackError("Android SDK not found. Install Android Studio or set ANDROID_HOME.")
    return AndroidSdk(directory)


def find_java_home() -> Path:
    java_home = next((home for home in _java_home_candidates() if is_supported_java(home)), None)
    if not java_home:
        raise KpackError(f"No JDK {OLDEST_JAVA}-{NEWEST_JAVA} found. Install Android Studio or set KPACK_JAVA_HOME.")
    return java_home


def is_supported_java(java_home: Path) -> bool:
    version = read_java_version(java_home)
    has_compiler = (java_home / "bin" / f"javac{EXECUTABLE_SUFFIX}").is_file()
    return has_compiler and version is not None and OLDEST_JAVA <= version <= NEWEST_JAVA


def read_java_version(java_home: Path) -> int | None:
    release_file = java_home / "release"
    if not release_file.is_file():
        return None
    match = JAVA_VERSION_PATTERN.search(release_file.read_text(encoding="utf-8", errors="replace"))
    return int(match.group(1)) if match else None


def _java_home_candidates() -> list[Path]:
    configured = [os.environ.get("KPACK_JAVA_HOME"), os.environ.get("JAVA_HOME")]
    return [
        *(Path(item) for item in configured if item),
        Path("/Applications/Android Studio.app/Contents/jbr/Contents/Home"),
        Path("C:/Program Files/Android/Android Studio/jbr"),
        Path("/opt/android-studio/jbr"),
        *_registered_mac_java_homes(),
        *sorted(Path("/usr/lib/jvm").glob("*"), reverse=True),
    ]


def _registered_mac_java_homes() -> list[Path]:
    if sys.platform != "darwin":
        return []
    listing = subprocess.run(["/usr/libexec/java_home", "-V"], capture_output=True, text=True).stderr
    return [Path(match) for match in re.findall(r"\s(/\S.*)$", listing, re.MULTILINE)]
