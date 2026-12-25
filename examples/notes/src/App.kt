// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import kotlinx.serialization.Serializable

@Serializable
object NoteList

@Serializable
object NoteEditor

@Composable
fun App() {
    val navigation = rememberNavController()

    NavHost(navigation, startDestination = NoteList) {
        composable<NoteList> { NoteListScreen(onAddNote = { navigation.navigate(NoteEditor) }) }
        composable<NoteEditor> { NoteEditorScreen(onDone = { navigation.popBackStack() }) }
    }
}
