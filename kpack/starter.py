# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import json
import re
from pathlib import Path

from kpack.config import CONFIG_FILE_NAME, RESERVED_WORDS, parse_config
from kpack.errors import KpackError

STARTER_GITIGNORE = """\
.kpack/
dist/
*.apk
*.jks
*.keystore
.DS_Store
"""
STARTER_SOURCE = """\
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

@Composable
fun App() {
    var tapCount by rememberSaveable { mutableIntStateOf(0) }

    Column(
        modifier = Modifier.fillMaxSize(),
        verticalArrangement = Arrangement.spacedBy(16.dp, Alignment.CenterVertically),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("Tapped $tapCount times", style = MaterialTheme.typography.headlineMedium)
        Button(onClick = { tapCount++ }) {
            Text("Tap me")
        }
    }
}
"""


def create_app(app_directory: Path, application_id: str | None) -> None:
    if app_directory.exists() and (not app_directory.is_dir() or any(app_directory.iterdir())):
        raise KpackError(f"{app_directory} already exists and is not empty.")
    name = app_directory.resolve().name
    application_id = application_id or _default_application_id(name)
    parse_config({"name": name, "id": application_id}, app_directory)
    (app_directory / "src").mkdir(parents=True)
    settings = [
        f"name = {json.dumps(name, ensure_ascii=False)}",
        f'id = "{application_id}"',
        'version = "1.0.0"',
        "packages = []",
    ]
    (app_directory / CONFIG_FILE_NAME).write_text("\n".join(settings) + "\n", encoding="utf-8")
    (app_directory / ".gitignore").write_text(STARTER_GITIGNORE, encoding="utf-8")
    (app_directory / "src" / "App.kt").write_text(STARTER_SOURCE, encoding="utf-8")


def _default_application_id(name: str) -> str:
    segment = re.sub(r"[^a-z0-9]", "", name.lower())
    is_usable = segment and segment[0].isalpha() and segment not in RESERVED_WORDS
    return f"com.example.{segment if is_usable else f'app{segment}'}"
