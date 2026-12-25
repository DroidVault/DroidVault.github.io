# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

from kpack import templates
from kpack.catalog import load_catalog, resolve_packages
from kpack.config import parse_config
from kpack.emulator import Avd, choose_avd
from kpack.errors import KpackError
from kpack.generator import KOTLIN_DIRECTORY, generate_project
from kpack.gradle import point_to_user_files, summarize_failure
from kpack.kotlin_source import ensure_package, parse_kotlin
from kpack.project import find_missing_package_hints, load_project
from kpack.starter import create_app
from kpack.watcher import take_snapshot, watch_changes

APP_SOURCE = "@Composable\nfun App() {}\n"
BASIC_CONFIG = 'name = "Demo"\nid = "com.example.demo"\n'


class AppFolderTest(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.app = Path(temporary_directory.name).resolve() / "app"
        self.write("app.toml", BASIC_CONFIG)

    def write(self, relative_path, text):
        path = self.app / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def generate(self):
        project = load_project(self.app)
        return generate_project(project, project.default_android_directory, None)


class KotlinSourceTest(unittest.TestCase):
    def test_package_is_added_without_moving_lines(self):
        source = '// note\n@file:OptIn(Foo::class)\n\nimport a.B\nfun x() {}\n'
        result = ensure_package(source, "com.example")
        self.assertEqual(result.count("\n"), source.count("\n"))
        self.assertIn("\npackage com.example; import a.B\n", result)

    def test_existing_package_is_kept(self):
        source = "/* license */\npackage com.other\n"
        self.assertEqual(ensure_package(source, "com.example"), source)
        self.assertEqual(parse_kotlin(source, "com.example").package, "com.other")

    def test_comments_and_strings_are_not_parsed_as_code(self):
        source = '// class A : Activity()\nval u = "https://x"\n/* @Composable fun App() */\nclass B : Activity()'
        parsed = parse_kotlin(source, "p")
        self.assertEqual(parsed.activities, ("B",))
        self.assertEqual(parsed.composables, ())

    def test_class_kinds_are_detected(self):
        source = (
            "class Repo(val a: Int) : Base()\nabstract class Shared : ComponentActivity()\n"
            "class Main : Listener, androidx.activity.ComponentActivity() {}\nclass Notes : Application()\n"
        )
        parsed = parse_kotlin(source, "p")
        self.assertEqual(parsed.activities, ("Main",))
        self.assertEqual(parsed.applications, ("Notes",))


class ConfigTest(unittest.TestCase):
    def parse(self, **values):
        return parse_config({"name": "Demo", "id": "com.example.demo", **values}, Path("."))

    def test_invalid_values_are_rejected(self):
        invalid_settings = [
            {"id": "demo"},
            {"id": "com.example.in"},
            {"min_sdk": 21},
            {"min_sdk": True},
            {"packages": "room"},
            {"packages": [1]},
            {"dependencies": ['a:b:1") }']},
            {"version": '1"'},
            {"release": {"keystore": "a.jks"}},
            {"metadata": {"key": 1}},
        ]
        for settings in invalid_settings:
            with self.subTest(settings), self.assertRaises(KpackError):
                self.parse(**settings)

    def test_misspelled_setting_gets_a_suggestion(self):
        with self.assertRaisesRegex(KpackError, "Did you mean 'packages'"):
            self.parse(pakages=[])


class CatalogTest(unittest.TestCase):
    def test_references_inside_the_catalog_exist(self):
        catalog = load_catalog()
        for package in catalog.packages.values():
            self.assertLessEqual(set(package.requires), catalog.packages.keys())
            self.assertLessEqual(set(package.plugins), catalog.plugins.keys())

    def test_required_packages_and_version_override(self):
        resolved = {item.name: item for item in resolve_packages(load_catalog(), ("retrofit@2.12.0",))}
        self.assertEqual(resolved["retrofit"].version, "2.12.0")
        self.assertIn("serialization", resolved)

    def test_unknown_package_gets_a_suggestion(self):
        with self.assertRaisesRegex(KpackError, "Did you mean 'retrofit'"):
            resolve_packages(load_catalog(), ("retrofitt",))


class ProjectTest(AppFolderTest):
    def test_app_composable_gets_an_activity(self):
        self.write("src/ui/App.kt", "package com.other.ui\n" + APP_SOURCE)
        output = self.generate()
        activity = (output / KOTLIN_DIRECTORY / "kpack_generated/MainActivity.kt").read_text()
        self.assertIn("import com.other.ui.App as AppContent", activity)

    def test_own_main_activity_is_used(self):
        self.write("MainActivity.kt", "class MainActivity : ComponentActivity()")
        self.write("Details.kt", "class DetailsActivity : ComponentActivity()")
        project = load_project(self.app)
        self.assertFalse(project.generates_activity)
        self.assertEqual(project.launcher_activity, "com.example.demo.MainActivity")
        self.assertEqual(project.other_activities, ("com.example.demo.DetailsActivity",))

    def test_missing_entry_point_is_explained(self):
        self.write("src/Other.kt", "fun other() {}")
        with self.assertRaisesRegex(KpackError, "No starting point"):
            load_project(self.app)

    def test_unlisted_import_gets_a_hint(self):
        self.write("src/App.kt", "import coil3.compose.AsyncImage\n" + APP_SOURCE)
        self.assertIn('"coil"', find_missing_package_hints(load_project(self.app))[0])

    def test_manifest_escapes_text(self):
        self.write("app.toml", 'name = "A & \\"B\\" <C>"\nid = "com.example.demo"\npermissions = ["camera"]')
        self.write("src/App.kt", APP_SOURCE)
        manifest = ElementTree.fromstring(templates.render_manifest(load_project(self.app)))
        namespace = "{http://schemas.android.com/apk/res/android}"
        self.assertEqual(manifest.find("application").get(f"{namespace}label"), 'A & "B" <C>')
        self.assertEqual(manifest.find("uses-permission").get(f"{namespace}name"), "android.permission.CAMERA")

    def test_starter_app_loads(self):
        starter = self.app.parent / "My Notes"
        create_app(starter, None)
        self.assertEqual(load_project(starter).config.id, "com.example.mynotes")
        ignored_patterns = (starter / ".gitignore").read_text().splitlines()
        self.assertLessEqual({"dist/", "*.apk", "*.jks", "*.keystore"}, set(ignored_patterns))


class GeneratorTest(AppFolderTest):
    def test_removed_sources_disappear_and_build_output_survives(self):
        self.write("src/App.kt", APP_SOURCE)
        extra_file = self.write("src/Extra.kt", "fun extra() {}")
        output = self.generate()
        build_file = output / "app/build/cache.bin"
        build_file.parent.mkdir()
        build_file.write_text("cache")
        extra_file.unlink()
        self.generate()
        self.assertFalse((output / KOTLIN_DIRECTORY / "Extra.kt").exists())
        self.assertTrue(build_file.exists())

    def test_unchanged_files_are_not_rewritten(self):
        self.write("src/App.kt", APP_SOURCE)
        generated_file = self.generate() / KOTLIN_DIRECTORY / "App.kt"
        modified_at = generated_file.stat().st_mtime_ns
        self.generate()
        self.assertEqual(generated_file.stat().st_mtime_ns, modified_at)

    def test_foreign_folder_is_never_overwritten(self):
        self.write("src/App.kt", APP_SOURCE)
        self.write("mine/keep.txt", "keep")
        with self.assertRaisesRegex(KpackError, "not created by kpack"):
            generate_project(load_project(self.app), self.app / "mine", None)

    def test_export_inside_the_app_folder_is_not_read_as_source(self):
        self.write("App.kt", APP_SOURCE)
        generate_project(load_project(self.app), self.app / "android", None)
        self.assertEqual(len(load_project(self.app).sources), 1)


class BuildOutputTest(AppFolderTest):
    def test_errors_point_to_user_files(self):
        self.write("src/App.kt", APP_SOURCE)
        project = load_project(self.app)
        android = project.default_android_directory
        line = f"e: file://{(android / KOTLIN_DIRECTORY / 'App.kt').as_posix()}:2:1 Oops"
        self.assertEqual(point_to_user_files(line, project, android), f"e: {self.app / 'src/App.kt'}:2:1 Oops")

    def test_failure_summary_prefers_compiler_errors(self):
        output = ["e: App.kt:1:1 Bad", "* What went wrong:", "Task failed", "* Try:", "> More"]
        self.assertEqual(summarize_failure(output), "App.kt:1:1 Bad")
        self.assertEqual(summarize_failure(output[1:]), "Task failed")


class AvdChoiceTest(unittest.TestCase):
    def test_running_avd_is_preferred(self):
        avds = [Avd("One", None), Avd("Two", "emulator-5554")]
        self.assertEqual(choose_avd(avds, None).name, "Two")
        self.assertEqual(choose_avd(avds, "One").name, "One")

    def test_ambiguous_choice_needs_a_name_without_a_terminal(self):
        with mock.patch("sys.stdin.isatty", return_value=False), self.assertRaisesRegex(KpackError, "--avd"):
            choose_avd([Avd("One", None), Avd("Two", None)], None)


class WatcherTest(AppFolderTest):
    def test_edits_additions_and_deletions_are_reported_but_output_is_ignored(self):
        first_file = self.write("src/App.kt", APP_SOURCE)
        pending_actions = [
            lambda: self.write("src/App.kt", APP_SOURCE + "\n"),
            lambda: self.write("src/New.kt", ""),
            lambda: self.write(".kpack/android/App.kt", "ignored"),
            first_file.unlink,
        ]
        sleep_count = 0

        def act_every_third_sleep(_):
            nonlocal sleep_count
            sleep_count += 1
            if sleep_count % 3 == 0:
                pending_actions.pop(0)()

        changes = watch_changes(self.app, take_snapshot(self.app), act_every_third_sleep)
        reported = [[path.name for path in next(changes)] for _ in range(3)]
        self.assertEqual(reported, [["App.kt"], ["New.kt"], ["App.kt"]])


if __name__ == "__main__":
    unittest.main()
