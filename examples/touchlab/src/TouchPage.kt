// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.foundation.gestures.rememberTransformableState
import androidx.compose.foundation.gestures.transformable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SwipeToDismissBox
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.material3.rememberSwipeToDismissBoxState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex
import kotlin.math.roundToInt
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private const val REFRESH_MILLISECONDS = 600L
private const val HUE_STEP_PER_FINGER = 67f
private const val FULL_CIRCLE_DEGREES = 360f
private val TASK_HEIGHT = 52.dp
private val PLAY_AREA_HEIGHT = 200.dp
private val ZOOM_RANGE = 0.5f..3f

@Composable
fun TouchPage() {
    var resetCount by remember { mutableIntStateOf(0) }
    var isRefreshing by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    PullToRefreshBox(
        isRefreshing = isRefreshing,
        onRefresh = {
            scope.launch {
                isRefreshing = true
                delay(REFRESH_MILLISECONDS)
                resetCount++
                isRefreshing = false
            }
        },
    ) {
        key(resetCount) {
            DemoList {
                Text("Pull down to reset", style = MaterialTheme.typography.labelLarge)
                PressDemo()
                TaskDemo()
                PinchDemo()
                FingerPaintDemo()
            }
        }
    }
}

@Composable
private fun PressDemo() {
    val haptics = LocalHapticFeedback.current
    var message by remember { mutableStateOf("Press me") }
    var isMenuOpen by remember { mutableStateOf(false) }

    DemoCard("One target, three actions", "Tap, double tap, or long press for a menu") {
        Box {
            PlayArea(
                Modifier.height(TASK_HEIGHT).combinedClickable(
                    onClick = { message = "Tapped" },
                    onDoubleClick = { message = "Loved ❤️" },
                    onLongClick = {
                        haptics.performHapticFeedback(HapticFeedbackType.LongPress)
                        isMenuOpen = true
                    },
                ),
            ) { Text(message) }
            DropdownMenu(expanded = isMenuOpen, onDismissRequest = { isMenuOpen = false }) {
                listOf("Pinned 📌", "Archived 🗂️").forEach { action ->
                    DropdownMenuItem(
                        text = { Text(action) },
                        onClick = {
                            message = action
                            isMenuOpen = false
                        },
                    )
                }
            }
        }
    }
}

@Composable
private fun TaskDemo() {
    val haptics = LocalHapticFeedback.current
    val tasks = remember { mutableStateListOf("Coffee", "Emails", "Workout", "Groceries") }
    val taskHeightPixels = with(LocalDensity.current) { TASK_HEIGHT.toPx() }
    var draggedTask by remember { mutableStateOf<String?>(null) }
    var dragOffset by remember { mutableFloatStateOf(0f) }

    fun dragBy(distance: Float) {
        dragOffset += distance
        val currentIndex = tasks.indexOf(draggedTask)
        val targetIndex = currentIndex + (dragOffset / taskHeightPixels).roundToInt()
        if (targetIndex == currentIndex || targetIndex !in tasks.indices) return
        tasks.add(targetIndex, tasks.removeAt(currentIndex))
        dragOffset -= (targetIndex - currentIndex) * taskHeightPixels
        haptics.performHapticFeedback(HapticFeedbackType.SegmentTick)
    }

    DemoCard("Direct manipulation", "Swipe a task away, or hold and drag to reorder") {
        Column {
            tasks.forEach { task ->
                key(task) {
                    val isDragged = task == draggedTask
                    SwipeToDismissBox(
                        state = rememberSwipeToDismissBoxState(),
                        backgroundContent = {},
                        onDismiss = {
                            haptics.performHapticFeedback(HapticFeedbackType.Confirm)
                            tasks.remove(task)
                        },
                        modifier = Modifier
                            .height(TASK_HEIGHT)
                            .padding(vertical = 2.dp)
                            .zIndex(if (isDragged) 1f else 0f)
                            .offset { IntOffset(0, if (isDragged) dragOffset.roundToInt() else 0) }
                            .pointerInput(Unit) {
                                detectDragGesturesAfterLongPress(
                                    onDragStart = {
                                        haptics.performHapticFeedback(HapticFeedbackType.LongPress)
                                        dragOffset = 0f
                                        draggedTask = task
                                    },
                                    onDragEnd = { draggedTask = null },
                                    onDragCancel = { draggedTask = null },
                                ) { change, distance ->
                                    change.consume()
                                    dragBy(distance.y)
                                }
                            },
                    ) {
                        PlayArea(Modifier.fillMaxHeight()) { Text(task) }
                    }
                }
            }
        }
    }
}

@Composable
private fun PinchDemo() {
    var zoom by remember { mutableFloatStateOf(1f) }
    var rotation by remember { mutableFloatStateOf(0f) }
    val animatedZoom by animateFloatAsState(zoom)
    val transformation = rememberTransformableState { _, zoomChange, _, rotationChange ->
        zoom = (zoom * zoomChange).coerceIn(ZOOM_RANGE)
        rotation += rotationChange
    }

    DemoCard("Two fingers", "Pinch to zoom and twist to rotate") {
        PlayArea(Modifier.height(PLAY_AREA_HEIGHT).transformable(transformation)) {
            Text(
                "🚀",
                style = MaterialTheme.typography.displayLarge,
                modifier = Modifier.graphicsLayer {
                    scaleX = animatedZoom
                    scaleY = animatedZoom
                    rotationZ = rotation
                },
            )
        }
        Text("Zoom ${(zoom * 100).roundToInt()}%, rotated ${rotation.roundToInt()}°")
    }
}

@Composable
private fun FingerPaintDemo() {
    val dots = remember { mutableStateListOf<Pair<Offset, Color>>() }
    var mostFingers by remember { mutableIntStateOf(0) }

    DemoCard("Every finger counts", "Paint with several fingers; each gets a color") {
        PlayArea(
            Modifier.height(PLAY_AREA_HEIGHT).pointerInput(Unit) {
                awaitEachGesture {
                    do {
                        val fingers = awaitPointerEvent().changes.filter { it.pressed }
                        mostFingers = maxOf(mostFingers, fingers.size)
                        fingers.forEach { finger ->
                            dots += finger.position to fingerColor(finger.id.value)
                            finger.consume()
                        }
                    } while (fingers.isNotEmpty())
                }
            },
        ) {
            Canvas(Modifier.matchParentSize()) {
                dots.forEach { (position, color) -> drawCircle(color, radius = 10.dp.toPx(), center = position) }
            }
        }
        Text("Most fingers at once: $mostFingers")
    }
}

private fun fingerColor(fingerId: Long) =
    Color.hsv((fingerId * HUE_STEP_PER_FINGER) % FULL_CIRCLE_DEGREES, saturation = 0.7f, value = 0.95f)

@Composable
fun PlayArea(modifier: Modifier = Modifier, content: @Composable BoxScope.() -> Unit) {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(MaterialTheme.colorScheme.secondaryContainer)
            .then(modifier),
        contentAlignment = Alignment.Center,
        content = content,
    )
}
