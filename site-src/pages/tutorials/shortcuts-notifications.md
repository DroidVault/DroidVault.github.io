# App shortcuts and notifications

Good apps are useful before you open them. Shortcuts appear when someone holds your launcher icon, and notifications bring them back at the right time. Both can open a specific screen.

## One way to open a screen

Both features send an **intent**, which is a message that starts your app. Put the name of the screen inside, and read it when the app opens:

{{code examples/touchlab/src/Shortcuts.kt requestedPage openPageIntent}}

`FLAG_ACTIVITY_CLEAR_TASK` starts the app fresh, so it always shows the requested screen.

## Launcher shortcuts

{{code examples/touchlab/src/Shortcuts.kt publishLauncherShortcuts}}

Call this once when the app starts. Then hold the icon on the home screen to see the list. Launchers usually show about four, so choose the actions people repeat.

## Read the request in Compose

The current activity holds the intent that started it:

{{code examples/touchlab/src/App.kt App}}

## Ask before you notify

Since Android 13, an app must ask before it can show notifications. List the permission in `app.toml`:

{{code examples/touchlab/app.toml}}

Then ask when the person does something that makes the reason clear, such as tapping a reminder button:

{{code examples/touchlab/src/PhonePage.kt NotificationDemo}}

If permission was already given, the result comes back right away without a dialog.

## Show the notification

{{code examples/touchlab/src/PhonePage.kt showNotification}}

Every notification belongs to a **channel**, which people can silence separately in the system settings. Create one channel for each kind of message.

> Touch Lab sets `min_sdk = 33`, which keeps this code short. If you support older versions, the notification permission doesn't exist below Android 13, so check the version before asking.
