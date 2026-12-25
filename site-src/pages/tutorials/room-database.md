# Save data on the phone with Room

Room stores data in a SQLite database and lets you use it with Kotlin types. SQL mistakes show up when you build, not when someone uses the app.

## Add the packages

{{code examples/notes/app.toml}}

Normally Room and Hilt need a code generator and extra Gradle plugins. kpack adds them for you.

## Describe the data

An **entity** is a table. A **DAO** holds the queries. The **database** ties them together:

{{code examples/notes/src/data/NoteDatabase.kt Note NoteDao NoteDatabase}}

`observeAll` returns a `Flow`. Whenever the table changes, it sends out the new list. `insert` is a `suspend` function, so it runs without blocking the screen.

## Create it once

An app should have a single database object. Hilt creates it and hands it to whoever needs it:

{{code examples/notes/src/data/NoteDatabase.kt DatabaseModule}}

## Connect it to the screen

The view model turns the flow into state and offers one action:

{{code examples/notes/src/NotesViewModel.kt}}

`WhileSubscribed` stops observing a few seconds after the screen goes away, which saves battery but survives a rotation.

The screen reads the state and never touches the database:

{{code examples/notes/src/screens/NoteListScreen.kt NoteListScreen}}

Save a note and the list updates by itself, because the table changed.

<img class="phone" src="/site/media/screens/notes.webp" alt="The Notes app showing five saved notes" width="720" height="1560" loading="lazy">

## Changing the table later

If you add a column after people have installed your app, increase the database `version` and describe the change:

```kotlin
val addPinned = object : Migration(1, 2) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL("ALTER TABLE Note ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
    }
}
```

Pass it to `addMigrations` on the database builder. Without a migration, the app crashes when it opens the old database.

## Is Room the right choice?

| You want to store | Use |
| --- | --- |
| Lists of things you search or sort | `room` |
| A few settings, such as a theme choice | `datastore` |
| Photos and documents | Files |
