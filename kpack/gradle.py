# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from kpack.errors import KpackError
from kpack.generator import KOTLIN_DIRECTORY, RESOURCE_DIRECTORY
from kpack.project import Project
from kpack.toolchain import IS_WINDOWS, find_java_home

TASK_PATTERN = re.compile(r"^> Task (\S+)")
COMPILER_ERROR_PREFIX = "e: "
COMPILER_WARNING_PREFIX = "w: "
FAILURE_START = "* What went wrong:"
FAILURE_END = "* Try:"
CLEAR_LINE = "\r\033[K"
STATUS_WIDTH = 78


@dataclass(frozen=True)
class BuildRequest:
    is_release: bool = False
    is_verbose: bool = False

    @property
    def variant(self) -> str:
        return "release" if self.is_release else "debug"


def build_apk(project: Project, android_directory: Path, request: BuildRequest) -> Path:
    script = android_directory / ("gradlew.bat" if IS_WINDOWS else "gradlew")
    command = [str(script), f":app:assemble{request.variant.capitalize()}", "--console=plain"]
    environment = {**os.environ, "JAVA_HOME": str(find_java_home())}
    process = subprocess.Popen(
        command,
        cwd=android_directory,
        env=environment,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = _follow_output(process, project, android_directory, request.is_verbose)
    if process.wait() != 0:
        raise KpackError("Build failed." if request.is_verbose else f"Build failed.\n{summarize_failure(output)}")
    return _find_apk(android_directory, request.variant)


def summarize_failure(output: list[str]) -> str:
    compiler_errors = list(dict.fromkeys(line for line in output if line.startswith(COMPILER_ERROR_PREFIX)))
    if compiler_errors:
        return "\n".join(line.removeprefix(COMPILER_ERROR_PREFIX) for line in compiler_errors)
    if FAILURE_START not in output:
        return "\n".join(output)
    failure = output[output.index(FAILURE_START) + 1 :]
    return "\n".join(failure[: failure.index(FAILURE_END)] if FAILURE_END in failure else failure).strip()


def point_to_user_files(line: str, project: Project, android_directory: Path) -> str:
    replacements = {
        android_directory / KOTLIN_DIRECTORY: project.source_directory,
        android_directory / RESOURCE_DIRECTORY: project.directory / "res",
    }
    for generated_directory, user_directory in replacements.items():
        line = line.replace(f"file://{generated_directory.as_posix()}", str(user_directory))
        line = line.replace(str(generated_directory), str(user_directory))
    return line


def _follow_output(process: subprocess.Popen, project: Project, android_directory: Path, is_verbose: bool) -> list[str]:
    shows_status = sys.stdout.isatty() and not is_verbose
    output = []
    try:
        for raw_line in process.stdout:
            line = point_to_user_files(raw_line.rstrip(), project, android_directory)
            output.append(line)
            task = TASK_PATTERN.match(line)
            if is_verbose:
                print(line, flush=True)
            elif line.startswith(COMPILER_WARNING_PREFIX):
                print(f"{CLEAR_LINE if shows_status else ''}warning: {line.removeprefix(COMPILER_WARNING_PREFIX)}")
            elif shows_status and (task or line.startswith("Downloading")):
                print(f"{CLEAR_LINE}  {(task.group(1) if task else line)[:STATUS_WIDTH]}", end="", flush=True)
    except KeyboardInterrupt:
        process.terminate()
        process.wait()
        raise
    finally:
        if shows_status:
            print(CLEAR_LINE, end="", flush=True)
    return output


def _find_apk(android_directory: Path, variant: str) -> Path:
    apk_files = list((android_directory / "app/build/outputs/apk" / variant).glob("*.apk"))
    if len(apk_files) != 1:
        raise KpackError(f"Expected one {variant} APK, found {len(apk_files)}.")
    return apk_files[0]
