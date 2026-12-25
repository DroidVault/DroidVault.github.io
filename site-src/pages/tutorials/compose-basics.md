# Jetpack Compose basics

Jetpack Compose is how modern Android apps draw their screens. You describe what the screen should look like for the current data, and Compose keeps it up to date.

## Composables are functions

A composable is a Kotlin function marked `@Composable`. It can call other composables. This one shows a message and a button:

{{code examples/gallery/src/App.kt RetryMessage}}

It doesn't know what retrying means. It only reports that the button was pressed, by calling `onRetry`. Passing data in and events out keeps composables easy to reuse.

## State makes screens change

Screens change when **state** changes. In the counter app, the text reads `tapCount` and the button increases it:

{{code examples/counter/src/App.kt App}}

| Tool | Survives redraws | Survives rotation |
| --- | --- | --- |
| a plain `var` | no | no |
| `remember { mutableStateOf(…) }` | yes | no |
| `rememberSaveable { mutableStateOf(…) }` | yes | yes |
| state in a `ViewModel` | yes | yes |

Use `rememberSaveable` for small things such as typed text, and a `ViewModel` for data you load.

## Layouts

Three layouts cover most screens:

- `Column` places items under each other.
- `Row` places items side by side.
- `Box` stacks items on top of each other.

A **modifier** changes size, spacing, shape or behavior. Order matters, because each step wraps the next one: `Modifier.padding(16.dp).background(color)` leaves the padding uncolored, and the reverse colors it.

## Text input

A text field shows the state you give it and reports what the person typed. You store the new value, and the field updates:

{{code examples/notes/src/screens/NoteEditorScreen.kt NoteEditorScreen}}

`safeDrawingPadding` keeps the form away from the status bar and the keyboard. The button stays disabled until there is something to save.

## Lists

For lists of any length, use `LazyColumn`. It only builds the rows that are visible:

{{code examples/notes/src/screens/NoteListScreen.kt NoteListScreen}}

The `key` tells Compose which row is which, so rows keep their state when the list changes. `Scaffold` arranges the top bar, the button and the content, and passes `padding` so that nothing is hidden.

## Common mistakes

- **State without remember.** The value resets each time the function runs again.
- **Slow work inside a composable.** Loading files or network data belongs in a `ViewModel`.
- **Ignoring the padding from Scaffold.** The first rows end up under the top bar.
