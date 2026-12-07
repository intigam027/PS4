# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A DualShock 4 controller tester for a PlayStation club, in two separate implementations of the same features (live button/stick/trigger view, 16-step guided test, vibration test, battery note, results):

- `main.py`: Python desktop app (Tkinter UI + pygame-ce for controller input). Most of this file is about it.
- `android/`: native Android app (Kotlin + Jetpack Compose); see "Android app" below.

There used to be a web version; it was removed on purpose — don't re-add it.

All user-facing text, and most comments, are in **Azerbaijani**. Write new UI strings in Azerbaijani too.

## Commands

```bash
pip install -r requirements.txt   # only dependency: pygame-ce (imported as `pygame`; conflicts with classic pygame, which has no Python 3.14 wheels)
python main.py                    # run the desktop app
```

The Android APK is built by GitHub Actions (`.github/workflows/android.yml`, on pushes to `main` touching `android/**` or manually), not locally: the machine has no Android SDK. Download the APK from the run's `ds4-yoxlama-apk` artifact. The workflow runs `gradle assembleDebug` with Gradle 8.11.1 (no wrapper is checked in); versions are AGP 8.7.3, Kotlin 2.1.0, Compose BOM 2024.12.01, compileSdk/targetSdk 35, minSdk 26.

There are no tests, linter or build tooling.

## Architecture

- **UI layer (top of `main.py`):** theme colours in class `T`; `mix()` colour interpolation and `round_rect()` smooth-polygon rounded rectangles; `Animator` (global `ANIM`) runs keyed tweens via `root.after` — a new tween with the same key cancels the old one. Custom canvas widgets: `ModernButton`, `Pill`, `ProgressBar`, `NavBar` (sidebar with sliding indicator), `Toast`. Avoid colour emoji in UI text (Tk on Linux can crash on them); use plain Unicode symbols.
- **App:** one class, `DualShockTester`. `__init__` holds the configuration (`DEADZONE`, `TRIGGER_THRESHOLD`, `TEST_TIMEOUT_MS`), the `state` dict of logical button keys, `TEST_SEQUENCE` and the button maps. Pages are frames built by `build_*_page` and switched with `show_page(i)` (0 Bağlantı, 1 Pult Yoxlama, 2 Test, 3 Vibrasiya, 4 Batareya, 5 Nəticələr, 6 Düymə Xəritəsi).
- **Two loops:** `poll_controller` (input, below) and `_tick` (~60 fps, `_animate_frame`) which only animates the visible page: radar rings, lightbar, smoothed stick knobs (`stick_target` → `stick_pos`), L2/R2 gauges (`trigger_target` → `trigger_val`), test countdown ring.
- **Controller drawing:** `_build_controller_canvas` registers each logical key in `self.btn_items` (shape, base/active colours, glyphs, "basıldı" pill); `update_visual(key, pressed)` animates from that registry.
- **Input loop:** `poll_controller` reschedules itself with `root.after` (every 30 ms when connected, 200 ms while waiting for a controller). It auto-connects to joystick index 0 and calls `_disconnect` when the device is removed. If SDL recognises the device as a game controller (`pygame._sdl2.controller`), `_read_controller` builds buttons/axes in the **W3C standard order** (0-3 face, 4/5 L1/R1, 6/7 L2/R2, 8 Share, 9 Options, 10/11 L3/R3, 12-15 D-pad, 16 PS, 17 Touchpad; axes 0-3 sticks, 4/5 triggers 0..1). Otherwise it falls back to raw joystick indices, whose layout varies by OS/driver. Either way the data goes to `process_inputs`.
- **`process_inputs` is the core.** It turns raw indices into the logical `state` through `active_map` (`{logical_key: button_index}`) and calls `update_visual` only when a key changes; it also sets stick/trigger targets for the animation loop. It also has fallbacks:
  - L2/R2 count as pressed if the mapped button is down **or** axis 4/5 is above `TRIGGER_THRESHOLD`.
  - The D-pad uses the hat value (SDL convention: up = `(0, 1)`) only when none of the mapped D-pad buttons are pressed.
  - In calibration mode it skips all of this and assigns the first pressed button index to the next entry in `calibration_keys`.
- **The guided test** (`check_test_step`) reads the already-computed `self.state[step['id']]`, so calibration and the fallbacks apply automatically. The `btn` field in `TEST_SEQUENCE` is not used by the Python test logic.
- **Button maps:** `DEFAULT_BTN_MAP` is the W3C standard order above. `ALTERNATIVE_MAP` is a layout seen on one specific controller. The "Düymə Xəritəsi" tab can edit the map, which is saved to `./mapping.json` (gitignored, relative to the working directory) and loaded automatically at startup.
- Rumble uses pygame's `Joystick.rumble`. Results can be exported to a TXT file.


## Known limitation

The PS (Home) button may not show up on some systems because the OS captures it. This is expected and is not a bug.

## Android app (`android/`)

A port of `main.py`, not a wrapper around it; changes to the test logic usually belong in both. Package `az.psclub.ds4tester`, three source files:

- `Tester.kt`: all logic and Compose state. `Ds4` holds the config (same `DEADZONE`, `TRIGGER_THRESHOLD`, `TEST_TIMEOUT_MS`), `TEST_SEQUENCE`, `CALIBRATION_KEYS` and `DEFAULT_MAP`. `Tester` mirrors `DualShockTester`: `process()` is the equivalent of `process_inputs` (L2/R2 axis fallback, D-pad from the hat only when no mapped D-pad key is down), and the test, calibration, rumble and export work as in Python.
- `MainActivity.kt`: intercepts gamepad input in `dispatchKeyEvent`/`dispatchGenericMotionEvent` before the Compose UI sees it, and listens for device add/remove through `InputManager.InputDeviceListener`. The manifest's `configChanges` includes `keyboard|navigation` so connecting a controller does not recreate the activity and lose test state.
- `App.kt` (theme `C`, tabs, the 7 pages) and `ControllerView.kt` (the controller drawn on a Canvas in a 1000×620 virtual space).

Differences from Python:

- Buttons are mapped by Android `KeyEvent` key codes (`KEYCODE_BUTTON_A`…), not SDL indices. The map is saved in SharedPreferences.
- Axes: left stick `X/Y`, right stick `Z/RZ`, triggers `LTRIGGER`/`BRAKE` and `RTRIGGER`/`GAS`. The D-pad usually arrives as `HAT_X/HAT_Y`, with **up = -1** (the opposite of SDL).
- Rumble goes through `InputDevice.vibratorManager` on API 31+ (`vibrator` on older versions). The battery level is read automatically through `InputDevice.batteryState` on API 31+, with manual selection as the fallback.
- Results are exported as TXT through the Storage Access Framework, or with the share sheet.

