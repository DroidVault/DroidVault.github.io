# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from kpack.errors import KpackError
from kpack.toolchain import IS_WINDOWS, AndroidSdk

BOOT_TIMEOUT_SECONDS = 300
BOOT_POLL_SECONDS = 1
ADB_QUERY_TIMEOUT_SECONDS = 15
INSTALL_TIMEOUT_SECONDS = 180
LOG_TAIL_LINES = 15
RUNNING_EMULATOR_PATTERN = re.compile(r"^(emulator-\d+)\s+device\b", re.MULTILINE)
AVD_NAME_PATTERN = re.compile(r"[\w.-]+")


@dataclass(frozen=True)
class Avd:
    name: str
    serial: str | None

    @property
    def is_running(self) -> bool:
        return self.serial is not None


def list_avds(sdk: AndroidSdk) -> list[Avd]:
    listing = subprocess.run([sdk.emulator, "-list-avds"], capture_output=True, text=True).stdout
    names = [line.strip() for line in listing.splitlines() if AVD_NAME_PATTERN.fullmatch(line.strip())]
    serials = _running_serials(sdk)
    return [Avd(name, serials.get(name)) for name in names]


def choose_avd(avds: list[Avd], requested_name: str | None) -> Avd:
    if not avds:
        raise KpackError("No AVDs installed. Create one in Android Studio: Tools > Device Manager.")
    names = ", ".join(avd.name for avd in avds)
    if requested_name:
        match = next((avd for avd in avds if avd.name == requested_name), None)
        if not match:
            raise KpackError(f"No AVD named '{requested_name}'. Installed: {names}")
        return match
    running_avds = [avd for avd in avds if avd.is_running]
    if len(running_avds) == 1:
        return running_avds[0]
    if len(avds) == 1:
        return avds[0]
    if not sys.stdin.isatty():
        raise KpackError(f"Pick an AVD with --avd. Installed: {names}")
    return _ask_for_avd(avds)


def ensure_running(sdk: AndroidSdk, avd_name: str, is_headless: bool) -> str:
    serial = _running_serials(sdk).get(avd_name)
    process = None
    log_file = Path(tempfile.gettempdir()) / f"kpack-{avd_name}.log"
    if not serial:
        print(f"Starting {avd_name}...", flush=True)
        process = _start_emulator(sdk, avd_name, is_headless, log_file)
    deadline = time.monotonic() + BOOT_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        serial = serial or _running_serials(sdk).get(avd_name)
        if serial and _has_booted(sdk, serial):
            return serial
        if process and process.poll() is not None:
            raise KpackError(f"{avd_name} stopped while starting.\n{_read_log_tail(log_file)}")
        time.sleep(BOOT_POLL_SECONDS)
    raise KpackError(f"{avd_name} did not finish booting in {BOOT_TIMEOUT_SECONDS} seconds. Log: {log_file}")


def install_and_launch(sdk: AndroidSdk, serial: str, apk: Path, application_id: str, activity: str) -> None:
    installation = _run_adb(sdk, serial, "install", "-r", "-d", str(apk), timeout_seconds=INSTALL_TIMEOUT_SECONDS)
    if installation.returncode != 0:
        details = (installation.stderr + installation.stdout).strip()
        raise KpackError(f"Install failed.\n{details}{_installation_hint(sdk, serial, details, application_id)}")
    launch_command = ["am", "start", "-S", "-W", "--activity-clear-task", "-n", f"{application_id}/{activity}"]
    launch = _run_adb(sdk, serial, "shell", *launch_command)
    if launch.returncode != 0 or "Error" in launch.stdout + launch.stderr:
        raise KpackError(f"The app was installed but did not start.\n{(launch.stdout + launch.stderr).strip()}")


def follow_logs(sdk: AndroidSdk, serial: str, application_id: str) -> None:
    process_ids = _run_adb(sdk, serial, "shell", "pidof", application_id).stdout.split()
    if process_ids:
        subprocess.run([sdk.adb, "-s", serial, "logcat", "-v", "brief", f"--pid={process_ids[0]}"])
        return
    print("The app is not running. Showing its most recent crashes.", flush=True)
    subprocess.run([sdk.adb, "-s", serial, "logcat", "-d", "-b", "crash", "-v", "brief"])


def _running_serials(sdk: AndroidSdk) -> dict[str, str]:
    devices = subprocess.run([sdk.adb, "devices"], capture_output=True, text=True).stdout
    serials = {}
    for serial in RUNNING_EMULATOR_PATTERN.findall(devices):
        name_lines = _run_adb(sdk, serial, "emu", "avd", "name").stdout.split()
        if name_lines:
            serials[name_lines[0]] = serial
    return serials


def _start_emulator(sdk: AndroidSdk, avd_name: str, is_headless: bool, log_file: Path) -> subprocess.Popen:
    headless_options = ["-no-window", "-no-audio"] if is_headless else []
    detached_options = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if IS_WINDOWS else {"start_new_session": True}
    )
    with log_file.open("wb") as log:
        return subprocess.Popen(
            [sdk.emulator, "-avd", avd_name, *headless_options],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            **detached_options,
        )


def _has_booted(sdk: AndroidSdk, serial: str) -> bool:
    return _run_adb(sdk, serial, "shell", "getprop", "sys.boot_completed").stdout.strip() == "1"


def _run_adb(
    sdk: AndroidSdk, serial: str, *arguments: str, timeout_seconds: int = ADB_QUERY_TIMEOUT_SECONDS
) -> subprocess.CompletedProcess:
    command = [str(sdk.adb), "-s", serial, *arguments]
    try:
        return subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, returncode=1, stdout="", stderr="adb did not respond in time.")


def _installation_hint(sdk: AndroidSdk, serial: str, details: str, application_id: str) -> str:
    if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" not in details:
        return ""
    return (
        "\nA copy signed with another key is installed. Removing it also deletes its data:"
        f"\n  {sdk.adb} -s {serial} uninstall {application_id}"
    )


def _read_log_tail(log_file: Path) -> str:
    return "\n".join(log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-LOG_TAIL_LINES:])


def _ask_for_avd(avds: list[Avd]) -> Avd:
    for number, avd in enumerate(avds, start=1):
        print(f"  {number}. {avd.name}{' (running)' if avd.is_running else ''}")
    while True:
        answer = input("AVD number: ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(avds):
            return avds[int(answer) - 1]
