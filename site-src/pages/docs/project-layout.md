# Project layout

An app is a folder with a config file and Kotlin code. Everything else is optional.

```
myapp/
  app.toml
  src/
    App.kt
  res/          optional Android resources
  assets/       optional bundled files
  icon.png      optional launcher icon
```

## The starting screen

kpack looks for a composable named `App` and shows it when the app opens:

```kotlin
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable

@Composable
fun App() {
    Text("Hello")
}
```

It wraps `App` in an activity with a Material 3 theme that follows the phone's colors and dark mode. To control this yourself, write a class named `MainActivity` and kpack uses that instead.

## Kotlin files

Put files directly in `src`, or in any folders below it. A file without a `package` line joins your app's package, so your files see each other without imports. Files with a `package` line are left as they are.

Your files are never changed. kpack works on copies.

## Resources

`res` works as in any Android project. Add `res/drawable/logo.xml` and use it as `R.drawable.logo`. Files in `assets` are packed as they are.

## Launcher icon

Save a square `icon.png` of about 512 by 512 pixels. kpack fits it into an adaptive icon. For full control, provide your own `res/mipmap-anydpi/ic_launcher.xml`. Without either, the app gets a simple default icon.

## Hilt apps

If you list the `hilt` package, kpack also writes the application class Hilt needs, unless you have your own.

## What gets generated

| File | Purpose |
| --- | --- |
| `settings.gradle.kts` | Project name and where libraries come from |
| `build.gradle.kts` | Versions of the build plugins |
| `app/build.gradle.kts` | SDK levels, signing and your libraries |
| `AndroidManifest.xml` | App name, icon, permissions and activities |
| `MainActivity.kt` | Shows your `App` composable |
| Gradle wrapper | Runs the right Gradle version |

These live in `.kpack/android` inside your app. The folder is ignored by git and safe to delete. [Android Gradle files explained](/site/tutorials/gradle-files/) describes each file.
