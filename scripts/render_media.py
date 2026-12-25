#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCENES = REPO_ROOT / "site-src" / "scenes"
STATIC = REPO_ROOT / "site-src" / "static"
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SHOWCASE_SIZE = (2400, 1080)
ICON_SIZE = (512, 512)
WEBP_QUALITY = "84"
JPEG_QUALITY = "88"
OUTPUTS = {
    "touch.html": (SHOWCASE_SIZE, STATIC / "media/showcase-touch.webp"),
    "watch.html": (SHOWCASE_SIZE, STATIC / "media/showcase-watch.webp"),
    "gallery.html": (SHOWCASE_SIZE, STATIC / "media/showcase-gallery.webp"),
    "notes.html": (SHOWCASE_SIZE, STATIC / "media/showcase-notes.webp"),
    "vault.html": (SHOWCASE_SIZE, STATIC / "media/showcase-vault.webp"),
    "readme.html": (SHOWCASE_SIZE, REPO_ROOT / "site-src/readme-banner.webp"),
    "kpack-social-card.html": ((1200, 630), STATIC / "media/kpack-social-card.jpg"),
    "social-card.html": ((1200, 630), STATIC / "media/social-card.jpg"),
    "icon.html": (ICON_SIZE, STATIC / "apple-touch-icon.png"),
    "org-icon.html": (ICON_SIZE, REPO_ROOT / "org-icon.png"),
}


def main():
    requested = sys.argv[1:] or list(OUTPUTS)
    with tempfile.TemporaryDirectory() as directory:
        for scene in requested:
            size, target = OUTPUTS[scene]
            screenshot = Path(directory) / f"{target.stem}.png"
            capture(SCENES / scene, size, screenshot, Path(directory) / "profile")
            convert(screenshot, target)
            print(f"rendered {target.relative_to(REPO_ROOT)}, {target.stat().st_size // 1024} KB")


def capture(scene, size, screenshot, profile):
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or MAC_CHROME
    command = [
        chrome,
        "--headless=new",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--user-data-dir={profile}",
        f"--window-size={size[0]},{size[1]}",
        "--virtual-time-budget=2000",
        f"--screenshot={screenshot}",
        scene.as_uri(),
    ]
    subprocess.run(command, check=True, capture_output=True)


def convert(screenshot, target):
    if target.suffix == ".webp":
        subprocess.run(["cwebp", "-quiet", "-q", WEBP_QUALITY, screenshot, "-o", target], check=True)
    elif target.suffix == ".jpg":
        command = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", JPEG_QUALITY, screenshot, "--out", target]
        subprocess.run(command, check=True, capture_output=True)
    else:
        shutil.copyfile(screenshot, target)


if __name__ == "__main__":
    main()
