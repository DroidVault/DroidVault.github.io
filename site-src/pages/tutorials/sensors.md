# Tilt, shake and other sensors in Compose

A phone knows how it is held, where it points and whether something is close to it. Reading a sensor takes one small helper.

## A helper that cleans up after itself

Sensors use battery, so listen only while the screen is visible. `LifecycleResumeEffect` starts and stops at the right moments:

{{code examples/touchlab/src/MotionPage.kt SensorEffect}}

These sensors need no permission. If a phone lacks one, nothing happens and nothing crashes.

## Tilt

The accelerometer also measures gravity, so it shows which way the phone leans:

{{code examples/touchlab/src/MotionPage.kt TiltDemo}}

`animateFloatAsState` smooths out the small jumps between readings.

## Shake

At rest the total force is about 9.8, which is gravity. A shake is far from that:

{{code examples/touchlab/src/MotionPage.kt ShakeDemo}}

The pause between shakes stops one movement from counting several times.

## Compass

The rotation vector combines several sensors into one steady reading:

{{code examples/touchlab/src/MotionPage.kt CompassDemo}}

## Something is close

The proximity sensor sits near the top of the screen. Many phones only report near or far:

{{code examples/touchlab/src/MotionPage.kt ProximityDemo}}

## Test sensors on the emulator

You can send readings from the terminal:

```shell
adb emu sensor set acceleration 4:7:4
adb emu sensor set proximity 0
adb emu sensor status
```

You can also open **Extended controls > Virtual sensors** in the emulator window and turn the phone with the mouse.

## Good manners

- Always give a button for the same action. Some phones have no such sensor, and some people can't shake a phone.
- Use `SENSOR_DELAY_UI` or slower. Faster rates cost battery and are rarely visible.
