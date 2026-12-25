# Touch gestures and haptics in Compose

Fingers can do more than click. These examples come from Touch Lab, an app that shows what feels good on a phone.

<img class="shot" src="/site/media/showcase-touch.webp" alt="Four Touch Lab screens with gesture and sensor demos" width="2400" height="1080">

```shell
kpack run examples/touchlab
```

## Tap, double tap and long press

`combinedClickable` gives one target three actions. A long press opens a menu right where the finger is:

{{code examples/touchlab/src/TouchPage.kt PressDemo}}

The short vibration tells the person that the press counted, before they lift the finger.

## Swipe away and drag to reorder

`SwipeToDismissBox` handles the swipe. `detectDragGesturesAfterLongPress` waits for a hold, so dragging doesn't get in the way of scrolling:

{{code examples/touchlab/src/TouchPage.kt TaskDemo}}

When the dragged row has moved more than half a row, the list swaps two items and gives a small tick.

## Pinch and twist

A transformable state reports how two fingers changed the zoom and rotation:

{{code examples/touchlab/src/TouchPage.kt PinchDemo}}

`graphicsLayer` applies the change while drawing, which keeps it smooth.

## Follow every finger

For full control, read the pointer events yourself. Every finger has an id that stays the same until it lifts:

{{code examples/touchlab/src/TouchPage.kt FingerPaintDemo}}

## Make gestures easy to find

- **Offer another way.** Not everyone can swipe or pinch. Put the same action in a menu too.
- **Keep targets large.** Aim for at least 48 by 48 dp.
- **Put main actions low.** Thumbs reach the bottom of the screen more easily than the top.
- **Vibrate with care.** Confirm something that happened, and don't buzz for every tap.
