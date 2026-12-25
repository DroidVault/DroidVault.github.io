// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

private const val STOP_TIMEOUT_MILLISECONDS = 5_000L

@HiltViewModel
class NotesViewModel @Inject constructor(private val noteDao: NoteDao) : ViewModel() {
    val notes = noteDao.observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(STOP_TIMEOUT_MILLISECONDS), emptyList())

    fun addNote(text: String) {
        viewModelScope.launch { noteDao.insert(Note(text = text)) }
    }
}
