# Android emulator and adb commands

kpack starts emulators and installs apps for you. When you want to look closer, these are the commands to know.

## Find the tools

`emulator` and `adb` are part of the Android SDK. On macOS, add them to your path like this:

```shell
export ANDROID_HOME="$HOME/Library/Android/sdk"
export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$PATH"
```

On Linux the SDK is usually in `~/Android/Sdk`, and on Windows in `%LOCALAPPDATA%\Android\Sdk`.

## Start an emulator

```shell
emulator -list-avds
emulator -avd Pixel_7_Pro
emulator -avd Pixel_7_Pro -no-window -no-audio
```

The last form has no window, which is useful in scripts. `kpack run --headless` does the same.

## See connected devices

```shell
adb devices
```

With more than one device, choose one with `-s`:

```shell
adb -s emulator-5554 shell getprop ro.build.version.release
```

## Install and start apps

```shell
adb install -r myapp.apk
adb shell am start -n com.example.counter/.MainActivity
adb shell am force-stop com.example.counter
adb uninstall com.example.counter
```

`-r` replaces an installed app and keeps its data. Uninstalling deletes the data.

## Read logs

```shell
adb logcat -s MyTag
adb logcat -b crash -d
adb logcat -c
```

The first shows only your own tag, the second prints recent crashes and the third clears the log. For one app, `kpack logs` is quicker.

## Screenshots and recordings

```shell
adb exec-out screencap -p > screen.png
adb shell screenrecord /sdcard/demo.mp4
adb pull /sdcard/demo.mp4
```

Stop the recording with Ctrl+C.

## Send touches

```shell
adb shell input tap 540 1200
adb shell input swipe 540 1600 540 600 300
adb shell input text hello
adb shell input keyevent BACK
```

A long press is a swipe that doesn't move:

```shell
adb shell input swipe 540 1200 540 1200 900
```

## Test difficult situations

| Command | What it tests |
| --- | --- |
| `adb shell cmd uimode night yes` | Dark mode |
| `adb shell settings put system font_scale 1.5` | Large text |
| `adb shell pm clear com.example.counter` | A first launch; deletes the app's data |
| `adb emu sensor set acceleration 4:7:4` | A tilted phone |
| `adb emu geo fix -122.084 37.422` | A location, longitude first |

## Common problems

- **INSTALL_FAILED_UPDATE_INCOMPATIBLE.** The installed copy was signed with another key. Uninstall it first, which also deletes its data.
- **device offline.** Run `adb kill-server`, then `adb devices`.
- **INSTALL_FAILED_OLDER_SDK.** The emulator is older than your app's `min_sdk`. Use a newer AVD.
