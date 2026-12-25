# Android Gradle files explained

kpack writes these files for you. Knowing what they do helps when you move to Android Studio or read someone else's project. Create a set to look at:

```shell
kpack generate counter -o counter-android
```

## Who does what

- **Gradle** is a general build tool. It runs tasks and downloads libraries.
- The **Android Gradle plugin** teaches Gradle to build Android apps.
- The **Kotlin plugin** compiles Kotlin, and the **Compose plugin** adds support for composables.

## settings.gradle.kts

Names the project, lists its modules and says where plugins and libraries come from. Most small apps have a single module called `app`.

```kotlin
dependencyResolutionManagement {
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "counter"
include(":app")
```

## build.gradle.kts

The file at the top sets plugin versions for all modules. `apply false` means "make this available, but don't use it here".

```kotlin
plugins {
    id("com.android.application") version "{{plugin-version}}" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "{{kotlin-version}}" apply false
}
```

## app/build.gradle.kts

This file describes the app. The important parts:

| Setting | Meaning |
| --- | --- |
| `namespace` | Package for generated code such as `R` |
| `applicationId` | The unique id on phones and in Google Play |
| `compileSdk` | Which Android features the compiler knows |
| `minSdk` | Oldest Android version that can install the app |
| `targetSdk` | The version whose behavior your app expects |
| `versionCode` | A number that must grow with each release |

Raising `compileSdk` doesn't change how the app behaves. Raising `targetSdk` can, so test after changing it.

## The Compose BOM

Compose is made of many libraries. The BOM is a list of versions that work together, so you state one version instead of ten:

```kotlin
implementation(platform("androidx.compose:compose-bom:2026.12.00"))
implementation("androidx.compose.material3:material3")
```

## The Gradle wrapper

`gradlew` and the `gradle/wrapper` folder download the exact Gradle version the project expects. Everyone who builds it gets the same one. Use `./gradlew` instead of a Gradle you installed yourself.

## AndroidManifest.xml

Tells Android about your app: its name, icon, permissions and activities. The activity with the `MAIN` action and `LAUNCHER` category is the one that opens from the home screen.

## Versions that must match

Most build trouble comes from versions that don't fit together:

- Each Android Gradle plugin needs a minimum Gradle version and JDK.
- The Compose plugin has the same version as Kotlin.
- New Compose versions need a recent `compileSdk`.

When you see `requires libraries and applications that depend on it to compile against version`, raise `compileSdk`. The [plugin release notes](https://developer.android.com/build/releases/gradle-plugin) list which versions belong together.

## Useful tasks

```shell
./gradlew :app:assembleDebug
./gradlew :app:dependencies
./gradlew --stop
```

They build a debug APK, show every library with its version, and stop the background Gradle process.
