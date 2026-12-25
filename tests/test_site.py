# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LICENSE_IDENTIFIER = "SPDX-License-Identifier: GPL-2.0-or-later"
sys.path[:0] = [str(REPO_ROOT / "scripts"), str(REPO_ROOT)]

from build_single_file import SHEBANG, SINGLE_FILE, render_archive
from code_samples import extract_declaration
from highlight import highlight
from markdown import render_markdown

from kpack.starter import STARTER_SOURCE


class SingleFileTest(unittest.TestCase):
    def test_published_file_matches_the_source(self):
        message = "run python3 scripts/build_site.py"
        self.assertEqual(SINGLE_FILE.read_bytes(), SHEBANG + render_archive(), message)

    def test_it_creates_and_generates_an_app_on_its_own(self):
        with tempfile.TemporaryDirectory() as directory:
            for arguments in (["new", "demo"], ["generate", "demo"]):
                subprocess.run([sys.executable, SINGLE_FILE, *arguments], cwd=directory, check=True, capture_output=True)
            wrapper = Path(directory) / "demo/.kpack/android/gradle/wrapper/gradle-wrapper.jar"
            self.assertEqual(wrapper.read_bytes(), (REPO_ROOT / "kpack/wrapper/gradle/wrapper/gradle-wrapper.jar").read_bytes())


class LicenseHeaderTest(unittest.TestCase):
    def test_every_source_file_starts_with_the_license(self):
        folders = ("kpack", "scripts", "tests", "examples", "site-src")
        sources = [
            path
            for folder in folders
            for path in (REPO_ROOT / folder).rglob("*")
            if path.suffix in {".py", ".kt", ".js", ".css"} and ".kpack" not in path.parts
        ]
        unlicensed = [
            str(path.relative_to(REPO_ROOT))
            for path in sources
            if LICENSE_IDENTIFIER not in "".join(path.read_text(encoding="utf-8").splitlines()[:2])
        ]
        self.assertEqual(unlicensed, [])

    def test_new_apps_do_not_carry_the_license(self):
        self.assertNotIn("SPDX", STARTER_SOURCE)


class MarkdownTest(unittest.TestCase):
    def test_inline_markup_is_escaped_outside_and_inside_code(self):
        rendered = render_markdown("Use `List<Note>` & **bold** [docs](/a/?b=1&c=2)")
        self.assertEqual(
            rendered,
            '<p>Use <code>List&lt;Note&gt;</code> &amp; <strong>bold</strong> <a href="/a/?b=1&amp;c=2">docs</a></p>',
        )

    def test_blocks(self):
        rendered = render_markdown("# Title one\n\n- a\n- b\n\n| A | B |\n| --- | --- |\n| 1 | 2 |")
        self.assertIn('<h1 id="title-one">Title one</h1>', rendered)
        self.assertIn("<ul><li>a</li><li>b</li></ul>", rendered)
        self.assertIn("<tbody><tr><td>1</td><td>2</td></tr></tbody>", rendered)


class CodeSampleTest(unittest.TestCase):
    SOURCE = "import a\n\n@Composable\nprivate fun First(\n    x: Int,\n) {\n\n    go()\n}\n\nval second = 1\n"

    def test_declaration_includes_annotations_and_whole_body(self):
        self.assertEqual(
            extract_declaration(self.SOURCE, "First", "App.kt"),
            "@Composable\nprivate fun First(\n    x: Int,\n) {\n\n    go()\n}",
        )

    def test_missing_declaration_stops_the_build(self):
        with self.assertRaises(SystemExit):
            extract_declaration(self.SOURCE, "Third", "App.kt")


class HighlightTest(unittest.TestCase):
    def test_code_is_escaped(self):
        self.assertIn("&lt;", highlight("val x: List<Int>", "kotlin"))
        self.assertEqual(highlight("<b>", ""), "&lt;b&gt;")


if __name__ == "__main__":
    unittest.main()
