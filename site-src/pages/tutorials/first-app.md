# Build your first Android app from the command line

You will create an app, run it on a virtual phone and change it while it runs. No Android experience is needed.

## 1. Install the tools

Install [Android Studio](https://developer.android.com/studio) and open it once. It downloads the Android SDK, which is the toolbox for building apps. Then create a virtual phone in **Tools > Device Manager**.

Next, [install kpack](/site/kpack/docs/install/) and check that everything is ready:

```shell
kpack doctor
```

Each line should start with `ok`.

## 2. Create the app

```shell
kpack new counter
```

You get two files that matter. The first says what the app is called:

{{code examples/counter/app.toml}}

The second is the app itself:

{{starter-code}}

## 3. Run it

```shell
kpack watch counter
```

Pick a phone if kpack asks. The first build downloads what it needs, which can take a few minutes. Then the app opens in the emulator.

<img class="phone" src="/site/media/screens/counter.webp" alt="The counter app after seven taps" width="720" height="1560" loading="lazy">

## 4. Change something

Leave `watch` running. Open `src/App.kt` in any editor, change `"Tap me"` to `"Add one"` and save. A few seconds later the button has its new label.

Now make a mistake on purpose. Change `tapCount++` to `tapCuont++` and save. kpack shows the file, line and column:

```
error: Build failed.
counter/src/App.kt:26:28 Unresolved reference 'tapCuont'.
```

Fix it, save, and the app is back.

## How the code works

- `@Composable` marks a function that describes part of the screen.
- `tapCount` is **state**. When it changes, Android redraws the text that uses it.
- `rememberSaveable` keeps the number when the phone rotates.
- `Column` places things under each other. `Modifier.fillMaxSize()` lets it use the whole screen.

## Next steps

Make a file to share with `kpack apk counter`, or continue with [Jetpack Compose basics](/site/tutorials/compose-basics/).
