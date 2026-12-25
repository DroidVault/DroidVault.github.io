// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import android.Manifest.permission.POST_NOTIFICATIONS
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.hardware.biometrics.BiometricManager.Authenticators.BIOMETRIC_WEAK
import android.hardware.biometrics.BiometricManager.Authenticators.DEVICE_CREDENTIAL
import android.hardware.biometrics.BiometricPrompt
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.os.CancellationSignal
import android.speech.RecognizerIntent
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts.RequestPermission
import androidx.activity.result.contract.ActivityResultContracts.StartActivityForResult
import androidx.activity.result.contract.ActivityResultContracts.TakePicturePreview
import androidx.compose.foundation.Image
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.net.toUri

private const val CHANNEL_ID = "reminders"
private const val NOTIFICATION_ID = 1
private val PHOTO_HEIGHT = 200.dp
private val TORCH_AREA_HEIGHT = 56.dp

@Composable
fun PhonePage() {
    DemoList {
        CameraDemo()
        VoiceDemo()
        FingerprintDemo()
        TorchDemo()
        NotificationDemo()
        OtherAppsDemo()
    }
}

@Composable
private fun CameraDemo() {
    val context = LocalContext.current
    var photo by remember { mutableStateOf<Bitmap?>(null) }
    val camera = rememberLauncherForActivityResult(TakePicturePreview()) { photo = it ?: photo }

    DemoCard("A camera in every pocket", "Snap a photo straight into the app") {
        photo?.let { Image(it.asImageBitmap(), contentDescription = "Your photo", Modifier.height(PHOTO_HEIGHT)) }
        Button(onClick = { context.openOrExplain { camera.launch(null) } }) { Text("Take photo") }
    }
}

@Composable
private fun VoiceDemo() {
    val context = LocalContext.current
    var spokenText by remember { mutableStateOf("") }
    val recognizer = rememberLauncherForActivityResult(StartActivityForResult()) { result ->
        val guesses = result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)
        spokenText = guesses?.firstOrNull() ?: spokenText
    }
    val listen = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)

    DemoCard("Talk instead of type", "Dictate a note hands-free") {
        if (spokenText.isNotEmpty()) Text("“$spokenText”")
        Button(onClick = { context.openOrExplain { recognizer.launch(listen) } }) { Text("Speak") }
    }
}

@Composable
private fun FingerprintDemo() {
    val context = LocalContext.current
    var message by remember { mutableStateOf("Secret: ••••••") }

    DemoCard("Your finger is the password", "Unlock with fingerprint, face or PIN") {
        Text(message)
        Button(onClick = { authenticate(context) { message = it } }) { Text("Unlock") }
    }
}

@Composable
private fun TorchDemo() {
    val context = LocalContext.current
    var isLit by remember { mutableStateOf(false) }

    DemoCard("Hold for light", "The flash stays on only while you press") {
        PlayArea(
            Modifier.height(TORCH_AREA_HEIGHT).pointerInput(Unit) {
                detectTapGestures(
                    onPress = {
                        isLit = switchTorch(context, isOn = true)
                        try {
                            tryAwaitRelease()
                        } finally {
                            if (isLit) switchTorch(context, isOn = false)
                            isLit = false
                        }
                    },
                )
            },
        ) { Text(if (isLit) "💡 On" else "Press and hold") }
    }
}

@Composable
private fun NotificationDemo() {
    val context = LocalContext.current
    val permission = rememberLauncherForActivityResult(RequestPermission()) { isGranted ->
        if (isGranted) showNotification(context) else context.explain("Notifications are turned off")
    }

    DemoCard("Reaches you anywhere", "Tap the notification to jump to the Motion page") {
        Button(onClick = { permission.launch(POST_NOTIFICATIONS) }) { Text("Notify me") }
    }
}

@Composable
private fun OtherAppsDemo() {
    val context = LocalContext.current
    val message = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, "Hello from Touch Lab!")
    val nearbyCoffee = Intent(Intent.ACTION_VIEW, "geo:0,0?q=coffee".toUri())

    DemoCard("Apps work together", "Hand over to any app you already use") {
        Button(onClick = { context.startActivity(Intent.createChooser(message, null)) }) { Text("Share") }
        Button(onClick = { context.openOrExplain { context.startActivity(nearbyCoffee) } }) { Text("Coffee near me") }
    }
}

private fun authenticate(context: Context, onResult: (String) -> Unit) {
    val callback = object : BiometricPrompt.AuthenticationCallback() {
        override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) = onResult("Secret: 🍕 at 8")
        override fun onAuthenticationError(errorCode: Int, reason: CharSequence) = onResult(reason.toString())
    }
    BiometricPrompt.Builder(context)
        .setTitle("Reveal the secret")
        .setAllowedAuthenticators(BIOMETRIC_WEAK or DEVICE_CREDENTIAL)
        .build()
        .authenticate(CancellationSignal(), context.mainExecutor, callback)
}

private fun switchTorch(context: Context, isOn: Boolean): Boolean {
    val cameras = context.getSystemService(CameraManager::class.java)
    return try {
        val cameraWithFlash = cameras.cameraIdList.firstOrNull { id ->
            cameras.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE) == true
        }
        if (cameraWithFlash == null) context.explain("This device has no flash")
        cameraWithFlash?.let { cameras.setTorchMode(it, isOn) }
        cameraWithFlash != null && isOn
    } catch (error: CameraAccessException) {
        context.explain("The camera is busy")
        false
    }
}

private fun showNotification(context: Context) {
    val notifications = context.getSystemService(NotificationManager::class.java)
    val channel = NotificationChannel(CHANNEL_ID, "Reminders", NotificationManager.IMPORTANCE_HIGH)
    val openMotionPage = PendingIntent.getActivity(
        context,
        NOTIFICATION_ID,
        openPageIntent(context, Page.Motion),
        PendingIntent.FLAG_IMMUTABLE,
    )
    notifications.createNotificationChannel(channel)
    notifications.notify(
        NOTIFICATION_ID,
        Notification.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_popup_reminder)
            .setContentTitle("Time to move")
            .setContentText("Tap to try the motion demos")
            .setContentIntent(openMotionPage)
            .setAutoCancel(true)
            .build(),
    )
}

private fun Context.openOrExplain(open: () -> Unit) {
    try {
        open()
    } catch (error: ActivityNotFoundException) {
        explain("No app can do this here")
    }
}

private fun Context.explain(message: String) = Toast.makeText(this, message, Toast.LENGTH_SHORT).show()
