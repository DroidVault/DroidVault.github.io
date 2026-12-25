# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import json
from xml.sax.saxutils import quoteattr

from kpack.catalog import GradlePlugin, versioned_coordinate
from kpack.config import AppConfig
from kpack.project import Project

JVM_TARGET = 17
KEYSTORE_PASSWORD_VARIABLE = "KPACK_KEYSTORE_PASSWORD"
KEY_PASSWORD_VARIABLE = "KPACK_KEY_PASSWORD"
THEME_NAME = "Theme.Kpack"
GRADLE_PROPERTIES = """\
org.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
org.gradle.configuration-cache=true
android.useAndroidX=true
kotlin.code.style=official
"""
THEME_XML = f"""\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="{THEME_NAME}" parent="android:Theme.Material.Light.NoActionBar" />
</resources>
"""
ICON_BACKGROUND_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="kpack_icon_background">#3D5AFE</color>
</resources>
"""
DEFAULT_ICON_FOREGROUND_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M54,32 L74,43 L54,54 L34,43 Z" />
    <path
        android:fillColor="#B3FFFFFF"
        android:pathData="M34,47 L52,57 L52,77 L34,67 Z M74,47 L56,57 L56,77 L74,67 Z" />
</vector>
"""
PNG_ICON_FOREGROUND_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<inset xmlns:android="http://schemas.android.com/apk/res/android"
    android:drawable="@drawable/kpack_icon_image"
    android:inset="18%" />
"""
ADAPTIVE_ICON_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/kpack_icon_background" />
    <foreground android:drawable="@drawable/kpack_icon_foreground" />
</adaptive-icon>
"""


def render_settings(config: AppConfig) -> str:
    project_name = "".join(character if character.isalnum() else "-" for character in config.name)
    return f"""\
pluginManagement {{
    repositories {{
        google()
        mavenCentral()
        gradlePluginPortal()
    }}
}}

dependencyResolutionManagement {{
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {{
        google()
        mavenCentral()
    }}
}}

rootProject.name = {kotlin_string(project_name)}
include(":app")
"""


def render_root_build(project: Project) -> str:
    toolchain = project.catalog.toolchain
    plugins = [
        GradlePlugin("com.android.application", toolchain.android_gradle_plugin),
        GradlePlugin("org.jetbrains.kotlin.android", toolchain.kotlin),
        GradlePlugin("org.jetbrains.kotlin.plugin.compose", toolchain.kotlin),
        *_package_plugins(project),
    ]
    lines = [f'    id("{plugin.id}") version "{plugin.version}" apply false' for plugin in plugins]
    return "\n".join(["plugins {", *lines, "}", ""])


def render_app_build(project: Project) -> str:
    config = project.config
    toolchain = project.catalog.toolchain
    plugin_ids = [
        "com.android.application",
        "org.jetbrains.kotlin.plugin.compose",
        *(plugin.id for plugin in _package_plugins(project)),
    ]
    plugin_lines = "\n".join(f'    id("{plugin_id}")' for plugin_id in plugin_ids)
    return f"""\
plugins {{
{plugin_lines}
}}

android {{
    namespace = "{config.id}"
    compileSdk {{
        version = release({toolchain.compile_sdk}) {{
            minorApiLevel = {toolchain.compile_sdk_minor}
        }}
    }}

    defaultConfig {{
        applicationId = "{config.id}"
        minSdk = {config.min_sdk}
        targetSdk = {config.target_sdk}
        versionCode = {config.version_code}
        versionName = "{config.version}"
    }}
{_render_signing(project)}
    compileOptions {{
        sourceCompatibility = JavaVersion.VERSION_{JVM_TARGET}
        targetCompatibility = JavaVersion.VERSION_{JVM_TARGET}
    }}

    buildFeatures {{
        compose = true
        buildConfig = true
    }}

    packaging {{
        resources.excludes += "/META-INF/{{AL2.0,LGPL2.1}}"
    }}
}}

dependencies {{
{_render_dependencies(project)}
}}
"""


def render_manifest(project: Project) -> str:
    permission_lines = [
        f"    <uses-permission android:name={quoteattr(permission)} />" for permission in _permission_names(project)
    ]
    needs_camera_feature = project.has_package("camera")
    feature_lines = ['    <uses-feature android:name="android.hardware.camera.any" android:required="false" />']
    application_attributes = [
        f"android:label={quoteattr(project.config.name)}",
        'android:icon="@mipmap/ic_launcher"',
        f'android:theme="@style/{THEME_NAME}"',
        'android:allowBackup="true"',
        'android:supportsRtl="true"',
    ]
    if project.application_class:
        application_attributes.insert(0, f'android:name="{project.application_class}"')
    metadata_lines = [
        f"        <meta-data android:name={quoteattr(name)} android:value={quoteattr(value)} />"
        for name, value in project.config.metadata.items()
    ]
    activity_lines = [
        f'        <activity android:name="{name}" android:exported="false" />' for name in project.other_activities
    ]
    return "\n".join(
        [
            '<?xml version="1.0" encoding="utf-8"?>',
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">',
            *permission_lines,
            *(feature_lines if needs_camera_feature else []),
            "    <application",
            *(f"        {attribute}" for attribute in application_attributes[:-1]),
            f"        {application_attributes[-1]}>",
            *metadata_lines,
            *activity_lines,
            f'        <activity android:name="{project.launcher_activity}" android:exported="true">',
            "            <intent-filter>",
            '                <action android:name="android.intent.action.MAIN" />',
            '                <category android:name="android.intent.category.LAUNCHER" />',
            "            </intent-filter>",
            "        </activity>",
            "    </application>",
            "</manifest>",
            "",
        ]
    )


def render_main_activity(project: Project) -> str:
    uses_hilt = project.has_package("hilt")
    hilt_import = "import dagger.hilt.android.AndroidEntryPoint\n" if uses_hilt else ""
    hilt_annotation = "@AndroidEntryPoint\n" if uses_hilt else ""
    return f"""\
package {project.config.id}

import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
{hilt_import}import {project.entry_import} as AppContent

{hilt_annotation}class MainActivity : ComponentActivity() {{
    override fun onCreate(savedInstanceState: Bundle?) {{
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {{
            MaterialTheme(colorScheme = systemColorScheme()) {{
                Surface(modifier = Modifier.fillMaxSize()) {{
                    AppContent()
                }}
            }}
        }}
    }}
}}

@Composable
private fun systemColorScheme() = when {{
    Build.VERSION.SDK_INT < Build.VERSION_CODES.S ->
        if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()
    isSystemInDarkTheme() -> dynamicDarkColorScheme(LocalContext.current)
    else -> dynamicLightColorScheme(LocalContext.current)
}}
"""


def render_hilt_application(project: Project) -> str:
    return f"""\
package {project.config.id}

import android.app.Application
import dagger.hilt.android.HiltAndroidApp

@HiltAndroidApp
class MainApplication : Application()
"""


def kotlin_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False).replace("$", "\\$")


def _package_plugins(project: Project) -> list[GradlePlugin]:
    names = dict.fromkeys(name for package in project.packages for name in package.plugins)
    return [project.catalog.plugins[name] for name in names]


def _render_dependencies(project: Project) -> str:
    catalog = project.catalog
    package_libraries = [
        versioned_coordinate(item, package.version) for package in project.packages for item in package.implementation
    ]
    processors = [versioned_coordinate(item, package.version) for package in project.packages for item in package.ksp]
    libraries = [*catalog.base_implementation, *package_libraries, *project.config.dependencies]
    lines = [
        f'implementation(platform("{catalog.base_platform}"))',
        *(f'implementation("{library}")' for library in dict.fromkeys(libraries)),
        *(f'debugImplementation("{library}")' for library in catalog.base_debug),
        *(f'ksp("{processor}")' for processor in dict.fromkeys(processors)),
    ]
    return "\n".join(f"    {line}" for line in lines)


def _render_signing(project: Project) -> str:
    release = project.config.release
    signing_name = "release" if release.keystore else "debug"
    signing_configuration = f"""
    signingConfigs {{
        create("release") {{
            storeFile = file({kotlin_string((project.directory / release.keystore).as_posix())})
            storePassword = System.getenv("{KEYSTORE_PASSWORD_VARIABLE}")
            keyAlias = {kotlin_string(release.key_alias)}
            keyPassword = System.getenv("{KEY_PASSWORD_VARIABLE}") ?: System.getenv("{KEYSTORE_PASSWORD_VARIABLE}")
        }}
    }}
""" if release.keystore else ""
    return f"""{signing_configuration}
    buildTypes {{
        release {{
            isMinifyEnabled = {str(release.minify).lower()}
            isShrinkResources = {str(release.minify).lower()}
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = signingConfigs.getByName("{signing_name}")
        }}
    }}
"""


def _permission_names(project: Project) -> list[str]:
    requested = [
        *(permission for package in project.packages for permission in package.permissions),
        *project.config.permissions,
    ]
    qualified = [name if "." in name else f"android.permission.{name.upper()}" for name in requested]
    return list(dict.fromkeys(qualified))
