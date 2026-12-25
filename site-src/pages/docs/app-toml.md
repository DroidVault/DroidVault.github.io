# app.toml

One small file describes your app. Only `name` and `id` are required.

## A full example

```toml
name = "My Notes"
id = "com.example.notes"
version = "1.0.0"
version_code = 1
min_sdk = 26
target_sdk = 36
entry = "App"
packages = ["navigation", "room", "coil@3.7.0"]
dependencies = ["com.google.zxing:core:3.6.0"]
permissions = ["camera", "android.permission.VIBRATE"]

[metadata]
"com.google.android.geo.API_KEY" = "your key"

[release]
minify = true
keystore = "release.jks"
key_alias = "upload"
```

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `name` | required | The name under the launcher icon |
| `id` | required | Unique app id, such as `com.example.notes` |
| `version` | `1.0.0` | The version people see |
| `version_code` | `1` | A whole number that must grow with each release |
| `min_sdk` | `26` | Oldest Android version supported; 26 is Android 8 |
| `target_sdk` | `36` | The Android version your app is designed for |
| `entry` | `App` | Name of the composable that starts the app |
| `packages` | none | [Known packages](/site/kpack/docs/packages/) by name |
| `dependencies` | none | Any other library as `group:artifact:version` |
| `permissions` | none | Android permissions |

## Packages and versions

A package name adds its libraries along with the Gradle plugins, code generators and permissions they need. To use another version, add it after an `@`:

```toml
packages = ["room@2.8.4"]
```

## Permissions

Short names work for Android's own permissions, so `"camera"` means `android.permission.CAMERA`. Write the full name for anything else. Some permissions, such as camera and location, also need you to [ask the person at runtime](https://developer.android.com/training/permissions/requesting).

## Metadata

Entries in `[metadata]` become `meta-data` in the Android manifest. Libraries such as Google Maps read their API key from there. Put quotes around names that contain dots.

## Release

| Setting | Meaning |
| --- | --- |
| `minify` | Shrink the app and remove unused code |
| `keystore` | Path to your keystore, relative to the app folder |
| `key_alias` | Name of the key inside the keystore |

Passwords never go in this file. Set `KPACK_KEYSTORE_PASSWORD` instead. The [release tutorial](/site/tutorials/release-apk/) walks through it.

## When something is wrong

kpack checks the file before building. A misspelled setting or package gets a suggestion:

```
error: Unknown package 'retrofitt'. Did you mean 'retrofit'? Run 'kpack packages' to list them.
```
