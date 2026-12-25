// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.LifecycleResumeEffect
import kotlin.math.abs
import kotlin.math.sqrt

private const val TILT_DISTANCE_PER_UNIT = 14f
private const val SHAKE_THRESHOLD = 8f
private const val SHAKE_PAUSE_NANOSECONDS = 700_000_000L
private const val ROTATION_MATRIX_SIZE = 9
private const val ORIENTATION_SIZE = 3
private val TILT_AREA_HEIGHT = 200.dp
private val TILT_LIMIT_X = -130f..130f
private val TILT_LIMIT_Y = -75f..75f
private val DICE_FACES = listOf("⚀", "⚁", "⚂", "⚃", "⚄", "⚅")

@Composable
fun MotionPage() {
    DemoList {
        TiltDemo()
        ShakeDemo()
        CompassDemo()
        ProximityDemo()
    }
}

@Composable
private fun TiltDemo() {
    var horizontalTilt by remember { mutableFloatStateOf(0f) }
    var verticalTilt by remember { mutableFloatStateOf(0f) }
    SensorEffect(Sensor.TYPE_ACCELEROMETER) { event ->
        horizontalTilt = -event.values[0]
        verticalTilt = event.values[1]
    }
    val x by animateFloatAsState((horizontalTilt * TILT_DISTANCE_PER_UNIT).coerceIn(TILT_LIMIT_X))
    val y by animateFloatAsState((verticalTilt * TILT_DISTANCE_PER_UNIT).coerceIn(TILT_LIMIT_Y))

    DemoCard("The phone is the controller", "Tilt to roll the ball") {
        PlayArea(Modifier.height(TILT_AREA_HEIGHT)) {
            Text("⚽", Modifier.offset(x.dp, y.dp), style = MaterialTheme.typography.displaySmall)
        }
    }
}

@Composable
private fun ShakeDemo() {
    val haptics = LocalHapticFeedback.current
    var face by remember { mutableIntStateOf(0) }
    var rollCount by remember { mutableIntStateOf(0) }
    var lastShakeAt by remember { mutableLongStateOf(0L) }
    SensorEffect(Sensor.TYPE_ACCELEROMETER) { event ->
        val (x, y, z) = event.values
        val force = abs(sqrt(x * x + y * y + z * z) - SensorManager.GRAVITY_EARTH)
        if (force > SHAKE_THRESHOLD && event.timestamp - lastShakeAt > SHAKE_PAUSE_NANOSECONDS) {
            lastShakeAt = event.timestamp
            face = DICE_FACES.indices.random()
            rollCount++
            haptics.performHapticFeedback(HapticFeedbackType.Confirm)
        }
    }

    DemoCard("Shake it", "Shake the phone to roll the dice") {
        Text(DICE_FACES[face], style = MaterialTheme.typography.displayLarge)
        Text("Rolls: $rollCount")
    }
}

@Composable
private fun CompassDemo() {
    var heading by remember { mutableFloatStateOf(0f) }
    SensorEffect(Sensor.TYPE_ROTATION_VECTOR) { event ->
        val rotationMatrix = FloatArray(ROTATION_MATRIX_SIZE)
        SensorManager.getRotationMatrixFromVector(rotationMatrix, event.values)
        val orientation = SensorManager.getOrientation(rotationMatrix, FloatArray(ORIENTATION_SIZE))
        heading = Math.toDegrees(orientation[0].toDouble()).toFloat()
    }

    DemoCard("Knows where you face", "Turn around; the arrow keeps pointing north") {
        Text("⬆", Modifier.rotate(-heading), style = MaterialTheme.typography.displayMedium)
    }
}

@Composable
private fun ProximityDemo() {
    var isCovered by remember { mutableStateOf(false) }
    SensorEffect(Sensor.TYPE_PROXIMITY) { event -> isCovered = event.values[0] < event.sensor.maximumRange }

    DemoCard("Touch without touching", "Cover the top of the screen with your hand") {
        Text(if (isCovered) "🙈 Peekaboo" else "🐵 I see you", style = MaterialTheme.typography.headlineMedium)
    }
}

@Composable
private fun SensorEffect(sensorType: Int, onReading: (SensorEvent) -> Unit) {
    val sensorManager = LocalContext.current.getSystemService(SensorManager::class.java)
    val currentOnReading by rememberUpdatedState(onReading)

    LifecycleResumeEffect(sensorType) {
        val listener = object : SensorEventListener {
            override fun onSensorChanged(event: SensorEvent) = currentOnReading(event)
            override fun onAccuracyChanged(sensor: Sensor, accuracy: Int) = Unit
        }
        sensorManager.getDefaultSensor(sensorType)?.let { sensor ->
            sensorManager.registerListener(listener, sensor, SensorManager.SENSOR_DELAY_UI)
        }
        onPauseOrDispose { sensorManager.unregisterListener(listener) }
    }
}
