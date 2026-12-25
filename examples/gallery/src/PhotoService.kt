// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import retrofit2.create
import retrofit2.http.GET
import retrofit2.http.Query

@Serializable
data class Photo(val id: String, val author: String) {
    val thumbnailUrl get() = "https://picsum.photos/id/$id/600/600"
}

interface PhotoService {
    @GET("v2/list")
    suspend fun listPhotos(@Query("limit") limit: Int): List<Photo>
}

private val json = Json { ignoreUnknownKeys = true }

val photoService: PhotoService = Retrofit.Builder()
    .baseUrl("https://picsum.photos/")
    .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
    .build()
    .create()
