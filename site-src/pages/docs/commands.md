# Commands

Every command that takes an app folder uses the current folder if you leave it out.

## Create an app

```shell
kpack new myapp
kpack new myapp --id com.yourname.myapp
```

Creates `app.toml`, `src/App.kt` and a `.gitignore`. The id identifies your app on a phone, so choose one you will keep.

## Run on an emulator

```shell
kpack run myapp
kpack run myapp --avd Pixel_7_Pro
```

Builds the app, starts the emulator if needed, then installs and opens the app. Without `--avd`, kpack uses the emulator that is already running, or asks you to pick one.

## Rebuild on every change

```shell
kpack watch myapp
```

Does the same as `run`, then watches your Kotlin files, `app.toml`, resources, assets and icon. After each change it rebuilds, reinstalls and restarts the app. If the build fails, it shows the error and waits for your next change.

## List emulators

```shell
kpack avds
```

## Build an APK

```shell
kpack apk myapp
kpack apk myapp --release
kpack apk myapp -o ~/Desktop/myapp.apk
```

APKs go to the app's `dist` folder. See [Sign and release your app](/site/tutorials/release-apk/) before you share a release build.

## Read logs

```shell
kpack logs myapp
```

Follows the logs of the running app. If the app is not running, it shows the most recent crashes on the emulator.

## Export the Android project

```shell
kpack generate myapp -o myapp-android
```

Writes a standard Gradle project that opens in Android Studio. Running it again overwrites the generated files, so make lasting changes in your app folder. kpack refuses to write into a non-empty folder it did not create.

## Find packages

```shell
kpack packages
kpack packages image
```

## Check your setup

```shell
kpack doctor
```

## Options

| Option | Works with | Effect |
| --- | --- | --- |
| `--avd NAME` | run, watch, logs | Use this emulator |
| `--headless` | run, watch | Start the emulator without a window |
| `--release` | run, watch, apk | Build the release variant |
| `--verbose` | run, watch, apk | Show everything Gradle prints |
| `-o PATH` | apk, generate | Choose where the result goes |

## Environment variables

| Variable | Purpose |
| --- | --- |
| `ANDROID_HOME` | Where your Android SDK is |
| `KPACK_JAVA_HOME` | Which JDK to use, version 17 to 25 |
| `KPACK_KEYSTORE_PASSWORD` | Password of your release keystore |
| `KPACK_KEY_PASSWORD` | Password of the key, if it differs |
