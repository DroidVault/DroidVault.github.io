# Sign and release your app

Android only installs signed apps. While you develop, a debug key is used automatically. For a release you need a key of your own.

## 1. Create a keystore

A keystore is a file that holds your key. Create it inside your app folder with `keytool`, which comes with every JDK:

```shell
keytool -genkeypair -keystore release.jks -alias upload -keyalg RSA -keysize 4096 -validity 10000
```

It asks for a password and a few details.

> Keep a backup of this file and its password somewhere safe. Phones only accept an update signed with the same key. Never put the keystore in git. Apps made with `kpack new` already ignore it.

## 2. Tell kpack about it

```toml
version = "1.0.0"
version_code = 1

[release]
minify = true
keystore = "release.jks"
key_alias = "upload"
```

`minify` removes code your app doesn't use, which makes it much smaller. Test the release build afterwards, because shrinking can remove code that is only reached through reflection.

## 3. Build the APK

Pass the password through the environment so that it isn't stored in a file. This way it stays out of your shell history too:

```shell
read -rs KPACK_KEYSTORE_PASSWORD
export KPACK_KEYSTORE_PASSWORD
kpack apk --release
```

The result is in `dist`. You can send this file to people or attach it to a GitHub release. They need to allow installs from that source on their phone.

## 4. Check the signature

`apksigner` is in the `build-tools` folder of your Android SDK:

```shell
apksigner verify --print-certs dist/MyApp-1.0.0-release.apk
```

## 5. Make a bundle for Google Play

Google Play asks for an **Android App Bundle** for new apps. Export the project and let Gradle build one with the same signing settings:

```shell
kpack generate -o ../myapp-android
cd ../myapp-android
./gradlew :app:bundleRelease
```

If Gradle can't find Java, set `JAVA_HOME` to the JDK that `kpack doctor` shows. The bundle is `app/build/outputs/bundle/release/app-release.aab`.

## 6. Before each update

- Increase `version_code`. Phones and Google Play reject a lower number.
- Change `version` to what people should see.
- Install the release over the previous one and check that saved data is still there.
- Check that `target_sdk` meets the current Google Play requirement.
