<h1 align="center">DroidVault · kpack</h1>

<p align="center">Free, open source Android tools and Jetpack Compose apps.</p>

<h2 align="center">Meet kpack, the command-line tool that builds and runs Android apps from just your Kotlin code.</h2>

<p align="center">
  <a href="https://droidvault.github.io/"><img src="https://img.shields.io/badge/website-droidvault.github.io-1a5fe0.svg" alt="Website: droidvault.github.io" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--2.0--or--later-3ddc84.svg" alt="License: GPL-2.0-or-later" /></a>
  <img src="https://img.shields.io/badge/kpack-v0.1.0-111317.svg" alt="kpack v0.1.0" />
  <img src="https://img.shields.io/badge/Python-3.11%2B%2C%20zero%20dependencies-3776ab.svg" alt="Python 3.11 or newer, zero dependencies" />
  <img src="https://img.shields.io/badge/Kotlin-Jetpack%20Compose-7f52ff.svg" alt="Kotlin and Jetpack Compose" />
</p>

<p align="center">
  <b>Website: <a href="https://droidvault.github.io/">droidvault.github.io</a></b> ·
  <a href="https://droidvault.github.io/site/kpack/">kpack</a> ·
  <a href="https://droidvault.github.io/site/kpack/docs/install/">Install</a> ·
  <a href="https://droidvault.github.io/site/apps/">Apps</a> ·
  <a href="https://droidvault.github.io/site/tutorials/">Android tutorials</a> ·
  <a href="https://droidvault.github.io/site/resources/">Official Android resources</a> ·
  <a href="https://droidvault.github.io/site/about/">About</a>
</p>

<p align="center">
  <a href="https://droidvault.github.io/"><img src="site-src/readme-banner.webp" width="100%" alt="DroidVault: open tools and apps for Android. kpack turns Kotlin code into a running app. Three phones show the Notes, Touch Lab and Photo Gallery apps in front of a vault door." /></a>
</p>

**DroidVault** is a growing collection of free, open source **Android** projects written in **Kotlin** and **Python**. It includes **kpack**, an **Android build tool for the command line** that creates the Gradle project, builds the APK and runs it on an emulator, three **Jetpack Compose example apps**, and **step-by-step Android tutorials**.

## Projects

| Project | What it is | Links |
|---|---|---|
| **[kpack](#kpack-build-android-apps-from-the-command-line)** | A command-line tool that turns a folder of Kotlin Compose code into a running Android app. One Python file, no dependencies. | [Overview](https://droidvault.github.io/site/kpack/) · [Install](https://droidvault.github.io/site/kpack/docs/install/) · [Download](https://droidvault.github.io/kpack.pyz) · [Source](kpack/) |
| **Touch Lab** | 14 small Compose demos: gestures, haptics, multi-touch, sensors, camera, voice, fingerprint, notifications and app shortcuts. | [About](https://droidvault.github.io/site/apps/#touch-lab) · [Source](examples/touchlab/) |
| **Photo Gallery** | Loads photos from a REST API with Retrofit and Coil, with loading, error and retry states. | [About](https://droidvault.github.io/site/apps/#photo-gallery) · [Source](examples/gallery/) |
| **Notes** | Saves notes with a Room database, Hilt dependency injection and type-safe Compose navigation. | [About](https://droidvault.github.io/site/apps/#notes) · [Source](examples/notes/) |
| **Android tutorials** | Eleven short lessons, from a first app to a signed release. | [Start](https://droidvault.github.io/site/tutorials/first-app/) · [All tutorials](https://droidvault.github.io/site/tutorials/) |

More tools and apps are on the way.

---

## kpack: build Android apps from the command line

**Write Kotlin. Skip the Android setup.** kpack writes the Gradle files, manifest, theme and icon, then builds the APK, starts an emulator and reinstalls the app each time you save.

[Install](https://droidvault.github.io/site/kpack/docs/install/) · [Commands](https://droidvault.github.io/site/kpack/docs/commands/) · [app.toml](https://droidvault.github.io/site/kpack/docs/app-toml/) · [Packages](https://droidvault.github.io/site/kpack/docs/packages/) · [FAQ](https://droidvault.github.io/site/kpack/faq/)

### What you can do with kpack

- **Create an Android app from the terminal** with one command and two short files
- **Build an APK from Kotlin source** without writing Gradle scripts or a manifest
- **List and start Android emulators (AVDs)** and install your app on them
- **Rebuild and reinstall on every save** with `kpack watch`
- **Add Room, Hilt, Retrofit, Coil, CameraX and more by name**, with matching versions, plugins and permissions
- **Sign and minify a release APK** with your own keystore
- **Export a standard Android Studio project** whenever you want to move on

### Quick start

```bash
wget https://droidvault.github.io/kpack.pyz
python3 kpack.pyz new myapp
python3 kpack.pyz watch myapp
```

On macOS, use `curl -LO` instead of `wget`. You need Python 3.11+ and [Android Studio](https://developer.android.com/studio), which brings the SDK, a JDK and the emulator. Run `python3 kpack.pyz doctor` to check your setup, and see [Install](https://droidvault.github.io/site/kpack/docs/install/) to add a `kpack` command.

You can also run `pip install .` in a copy of this repository.

### A complete Android app

`app.toml`

```toml
name = "Hello"
id = "com.example.hello"
```

`src/App.kt`

```kotlin
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable

@Composable
fun App() {
    Text("Hello")
}
```

Need a database, images or navigation? Add names, and kpack brings matching versions, Gradle plugins and permissions:

```toml
packages = ["room", "hilt", "coil", "navigation"]
```

### kpack commands

| Command | What it does |
|---|---|
| `kpack new <folder>` | Create a starter app |
| `kpack run [app] [--avd NAME]` | Build, install and start the app |
| `kpack watch [app] [--avd NAME]` | Run, then rebuild and reinstall on every change |
| `kpack avds` | List installed emulators |
| `kpack apk [app] [--release]` | Build an APK into `dist/` |
| `kpack generate [app] [-o FOLDER]` | Export the full Android Studio project |
| `kpack logs [app]` | Follow the app's logs, or show its last crash |
| `kpack packages [search]` | List the package names you can use |
| `kpack doctor` | Check the SDK, JDK and emulators |

The apps in [`examples`](examples) are all built with kpack. Try one with `kpack run examples/touchlab`.

### What kpack can't do yet

- `watch` restarts the app after each change. It is not hot reload.
- `run` and `watch` work with emulators only. For a real phone, build an APK and install it.
- Firebase, services and home screen widgets have no `app.toml` setting. Use `kpack generate` and continue in Android Studio.
- Tested on macOS. Linux and Windows are supported in the code but untested.

---

## Learn Android with Kotlin and Jetpack Compose

[Your first app](https://droidvault.github.io/site/tutorials/first-app/) ·
[Compose basics](https://droidvault.github.io/site/tutorials/compose-basics/) ·
[Navigation](https://droidvault.github.io/site/tutorials/navigation/) ·
[Room database](https://droidvault.github.io/site/tutorials/room-database/) ·
[REST API and images](https://droidvault.github.io/site/tutorials/rest-api-images/) ·
[Touch gestures](https://droidvault.github.io/site/tutorials/touch-gestures/) ·
[Sensors](https://droidvault.github.io/site/tutorials/sensors/) ·
[Shortcuts and notifications](https://droidvault.github.io/site/tutorials/shortcuts-notifications/) ·
[Emulator and adb](https://droidvault.github.io/site/tutorials/emulator-adb/) ·
[Gradle files explained](https://droidvault.github.io/site/tutorials/gradle-files/) ·
[Sign and release](https://droidvault.github.io/site/tutorials/release-apk/)

## Official Android and Kotlin resources

| Resource | What it covers |
|---|---|
| [Android developer guides](https://developer.android.com/get-started/overview) | The official home for how Android apps work. |
| [Android Basics with Compose](https://developer.android.com/courses/android-basics-compose/course) | Google's free course for people new to programming. |
| [Kotlin tour](https://kotlinlang.org/docs/kotlin-tour-welcome.html) | Learn Kotlin's syntax in short, runnable chapters. |
| [Jetpack Compose documentation](https://developer.android.com/develop/ui/compose/documentation) | Layouts, components, theming and animation. |
| [Save data with Room](https://developer.android.com/training/data-storage/room) | Entities, DAOs, queries and migrations. |
| [Command-line tools](https://developer.android.com/tools) | sdkmanager, avdmanager, adb and the rest. |
| [Android Debug Bridge (adb)](https://developer.android.com/tools/adb) | Install, inspect and control a device. |
| [Sign your app](https://developer.android.com/studio/publish/app-signing) | Upload keys, app signing keys and Play App Signing. |

The [resources page](https://droidvault.github.io/site/resources/) has the full list, sorted by topic.

## Questions

<details>
<summary><b>Can I build an Android app without opening Android Studio?</b></summary>

Yes. You need Android Studio installed once, because it brings the Android SDK, a JDK and the emulator. After that you can write Kotlin in any editor and use kpack from the terminal to build, run and package the app.
</details>

<details>
<summary><b>Do I need to know Gradle?</b></summary>

No. kpack writes every Gradle file from your app.toml. If you want to learn how those files work, the Gradle tutorial explains each one.
</details>

<details>
<summary><b>Is kpack free, and who owns the apps I make?</b></summary>

kpack is free software under the GNU GPL, version 2 or later. Apps you make with it are entirely yours: an exception in the license notice lets you publish or sell them under any terms. The example apps are GPL, so if you share an app that includes their code, that app must be GPL too.
</details>

<details>
<summary><b>Can I move my app to Android Studio later?</b></summary>

Yes. Run kpack generate with an output folder and open that folder in Android Studio. It is a standard Gradle project and no longer needs kpack.
</details>

<details>
<summary><b>Is kpack watch the same as hot reload?</b></summary>

No. It rebuilds, reinstalls and restarts the app, so the screen you were on is not kept. Data saved on the phone stays.
</details>

<details>
<summary><b>Can I use a real phone?</b></summary>

kpack run and kpack watch work with emulators only. For a real phone, build a file with kpack apk and install it with adb install, or copy it to the phone.
</details>

[All questions](https://droidvault.github.io/site/kpack/faq/)

---

## Work on this repository

| Path | What it is |
|---|---|
| `kpack/` | The kpack tool. Package names and versions are in `kpack/catalog.toml`. |
| `examples/` | The apps, each a folder with `app.toml` and Kotlin files. |
| `site-src/` | Website sources. New tools and apps are listed in `site-src/projects.json`, and pages in `site-src/pages.json`. |
| `kpack.pyz`, `index.html`, `site/` | Generated. Don't edit these. |

```bash
python3 -m unittest discover -s tests
python3 scripts/build_site.py
python3 -m http.server
```

`build_site.py` builds `kpack.pyz` and every page, and stops on broken links or missing search metadata. `scripts/check_links.py` checks links to other sites. `scripts/render_media.py` redraws the showcase images and needs Chrome, `cwebp` and macOS.

To publish, rebuild, commit the generated files and push. GitHub Pages serves the repository root.

---

## Keywords

android, kotlin, jetpack compose, android cli, android command line tool, android build tool, build apk from command line, kotlin to apk, build android app without android studio, android project generator, android app template, kotlin compose starter, gradle generator, no gradle setup, android emulator cli, start avd from terminal, avd manager, adb, live reload android, watch and rebuild, compose example app, jetpack compose tutorial, compose gestures, android haptics, android sensors, room database example, hilt example, retrofit example, coil image loading, compose navigation, sign apk, release apk, material 3, android for beginners, learn android, python cli, single file tool, open source android apps, droidvault, kpack

---

## License

Copyright (C) 2026 Abhishek Sengar

DroidVault is free software: you can redistribute it and/or modify it under the terms of the [GNU General Public License](LICENSE), version 2 or (at your option) any later version (`GPL-2.0-or-later`).

**Apps you make with kpack are yours.** An [exception](NOTICE) lets you license them however you like, even though they contain starter code written by kpack. The apps in `examples/` are GPL, so an app that includes their code and is shared with others must be GPL too.

kpack includes the Gradle Wrapper, licensed under Apache 2.0. See [NOTICE](NOTICE).

Android is a trademark of Google LLC. DroidVault is an independent project, not affiliated with or endorsed by Google.
