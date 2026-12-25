# Packages

kpack knows {{package-count}} Android libraries by name. Add the ones you need to `app.toml`:

```toml
packages = ["navigation", "room", "coil"]
```

## Always included

Every app already has Jetpack Compose with Material 3, the Compose animation and foundation libraries, activity, lifecycle and view model support. You don't need to list these.

kpack {{version}} builds with Kotlin {{kotlin-version}} and version {{plugin-version}} of the Android Gradle plugin.

## All packages

{{package-reference}}

## Use any other library

Put its full coordinates in `dependencies`. kpack looks in Google's Maven repository and Maven Central.

```toml
dependencies = ["com.google.zxing:core:3.6.0"]
```

Libraries that need their own Gradle plugin, such as Firebase, can't be added this way yet.
