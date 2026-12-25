// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import java.io.IOException
import kotlinx.coroutines.launch
import retrofit2.HttpException

private const val PHOTO_LIMIT = 30

sealed interface GalleryState {
    data object Loading : GalleryState
    data object Failed : GalleryState
    data class Loaded(val photos: List<Photo>) : GalleryState
}

class GalleryViewModel : ViewModel() {
    var state by mutableStateOf<GalleryState>(GalleryState.Loading)
        private set

    init {
        load()
    }

    fun load() {
        state = GalleryState.Loading
        viewModelScope.launch {
            state = try {
                GalleryState.Loaded(photoService.listPhotos(PHOTO_LIMIT))
            } catch (error: IOException) {
                GalleryState.Failed
            } catch (error: HttpException) {
                GalleryState.Failed
            }
        }
    }
}
