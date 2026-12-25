#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_SOURCE = REPO_ROOT / "site-src"
SETTINGS = json.loads((SITE_SOURCE / "site.json").read_text())
LINK_SOURCES = [REPO_ROOT / "README.md", REPO_ROOT / "kpack/catalog.toml"]
URL_PATTERN = re.compile(r"https://[^\s\"'<>)`\\]+")
UNCHECKED_HOSTS = ("https://www.linkedin.com", "https://img.shields.io", "https://schema.org")
TIMEOUT_SECONDS = 25
PARALLEL_REQUESTS = 10
SUCCESS_STATUS = "200"


def main():
    pages = [path for path in SITE_SOURCE.rglob("*") if path.suffix in (".md", ".html", ".json")]
    urls = {url.rstrip(".,") for path in [*LINK_SOURCES, *pages] for url in URL_PATTERN.findall(path.read_text())}
    own_site = (SETTINGS["origin"], SETTINGS["repository"])
    external_urls = sorted(url for url in urls if not url.startswith((*own_site, *UNCHECKED_HOSTS)) and "{{" not in url)
    with ThreadPoolExecutor(PARALLEL_REQUESTS) as executor:
        results = list(executor.map(fetch_status, external_urls))
    problems = [f"{status} {url} -> {final_url}" for url, (status, final_url) in zip(external_urls, results) if status != SUCCESS_STATUS]
    moved = [f"{url} -> {final_url}" for url, (status, final_url) in zip(external_urls, results) if status == SUCCESS_STATUS and is_moved(url, final_url)]
    print(f"checked {len(external_urls)} links")
    print("\n".join(["moved:", *moved, "broken:", *problems]))
    return 1 if problems else 0


def fetch_status(url):
    command = ["curl", "-sSL", "-m", str(TIMEOUT_SECONDS), "-A", "Mozilla/5.0", "-o", "/dev/null", "-w", "%{http_code} %{url_effective}", url]
    output = subprocess.run(command, capture_output=True, text=True).stdout
    status, _, final_url = output.partition(" ")
    return status, final_url


def is_moved(url, final_url):
    return url.split("#")[0].rstrip("/") != final_url.split("#")[0].split("?")[0].rstrip("/")


if __name__ == "__main__":
    sys.exit(main())
