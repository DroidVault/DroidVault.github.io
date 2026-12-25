# Move between screens with Compose navigation

Most apps have more than one screen. The navigation library keeps track of where the person is and makes the back button work.

## Add the package

{{code examples/notes/app.toml}}

`navigation` also adds Kotlin serialization, which it uses for routes.

## Define routes and connect them

Each screen gets a **route**, which is a small serializable type. `NavHost` links every route to the composable that draws it:

{{code examples/notes/src/App.kt}}

`startDestination` is the first screen. `navigate` opens another one on top, and `popBackStack` returns.

## Keep screens independent

Look at what the screens receive: `onAddNote` and `onDone`. They don't know about the navigation controller. That makes them easy to preview, test and reuse.

## Pass data to a screen

Use a class instead of an object when a screen needs input. Its properties become the arguments:

```kotlin
@Serializable
data class NoteDetails(val noteId: Long)

composable<NoteDetails> { entry ->
    val details = entry.toRoute<NoteDetails>()
    NoteDetailsScreen(details.noteId)
}

navigation.navigate(NoteDetails(noteId = 7))
```

Pass an id rather than the whole note. The screen then loads the current version, which can't be out of date.

## The back stack

Every `navigate` call adds a screen to a stack, and going back removes one. After a login screen you often want the opposite, so that back doesn't return there:

```kotlin
navigation.navigate(Home) {
    popUpTo<Login> { inclusive = true }
}
```

## Try it

```shell
kpack run examples/notes
```
