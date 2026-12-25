# Load a REST API and show images

This app asks a web service for a list of photos and shows them in a grid. It also handles the moments when the network is slow or missing.

<img class="shot" src="/site/media/showcase-gallery.webp" alt="The Photo Gallery app beside its Retrofit code" width="2400" height="1080">

## Add the packages

{{code examples/gallery/app.toml}}

Retrofit talks to the web service and Coil loads the images. kpack adds JSON support and the internet permission along with them.

## Describe the service

Retrofit turns an interface into working network code. Each function is one request:

{{code examples/gallery/src/PhotoService.kt}}

`Photo` lists only the fields the app needs. `ignoreUnknownKeys` skips the rest.

## Model every state

A screen that loads data is always in one of three states. Naming them means you can't forget one:

{{code examples/gallery/src/GalleryViewModel.kt GalleryState GalleryViewModel}}

`viewModelScope.launch` starts the request without freezing the screen, and stops it if the screen closes for good. `IOException` means the network failed. `HttpException` means the server answered with an error.

## Draw each state

{{code examples/gallery/src/App.kt App PhotoGrid PhotoTile}}

`AsyncImage` downloads the picture, keeps a copy and scales it to fit. The `aspectRatio` reserves the space beforehand, so the grid doesn't jump while pictures arrive.

## Try the error state

Turn on airplane mode in the emulator and start the app again. You should see the message and the **Try again** button. Turn airplane mode off and press it.

## If every request fails

- **Trust anchor for certification path not found.** Your network inspects HTTPS traffic, which is common in offices. Try another network.
- **Cleartext communication not permitted.** Android blocks `http://` addresses. Use `https://`.
- **Unable to resolve host.** The emulator has no internet connection. Restart it.

Run `kpack logs` while you test to see messages from your own `Log` calls.
