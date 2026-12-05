# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A DualShock 4 controller tester for a PlayStation club. It comes in two independent versions with the same features (live button/stick/trigger view, a 16-step guided test, vibration test, manual battery note, results):

- **Desktop:** `main.py`, Python with Tkinter for the UI and pygame for joystick input.
- **Web:** `index.html` + `css/style.css` + `js/script.js`, using the browser Gamepad API. There is no build step.

All user-facing text, and most comments, are in **Azerbaijani**. Write new UI strings in Azerbaijani too.

## Commands

```bash
pip install -r requirements.txt   # only dependency: pygame-ce (imported as `pygame`; conflicts with classic pygame, which has no Python 3.14 wheels)
python main.py                    # run the desktop app
```

For the web version, open `index.html` in Chrome, Edge or Firefox and click "Pulta Bağlan".

There are no tests, linter or build tooling.

## Architecture

### Desktop (`main.py`)
- Everything is in one class, `DualShockTester`. `__init__` holds the configuration (`DEADZONE`, `TRIGGER_THRESHOLD`, `TEST_TIMEOUT_MS`), the `state` dict of logical button keys, `TEST_SEQUENCE` and the button maps. The UI is a `ttk.Notebook` whose tabs are built by the `build_*_tab` methods.
- **Input loop:** `poll_controller` reschedules itself with `root.after` (every 30 ms when connected, 200 ms while waiting for a controller). It auto-connects to joystick index 0 and calls `_disconnect` when the device is removed. If SDL recognises the device as a game controller (`pygame._sdl2.controller`), `_read_controller` builds buttons/axes in the **W3C standard order** (0-3 face, 4/5 L1/R1, 6/7 L2/R2, 8 Share, 9 Options, 10/11 L3/R3, 12-15 D-pad, 16 PS, 17 Touchpad; axes 0-3 sticks, 4/5 triggers 0..1). Otherwise it falls back to raw joystick indices, whose layout varies by OS/driver. Either way the data goes to `process_inputs`.
- **`process_inputs` is the core.** It turns raw indices into the logical `state` through `active_map` (`{logical_key: button_index}`) and calls `update_visual` only when a key changes. It also has fallbacks:
  - L2/R2 count as pressed if the mapped button is down **or** axis 4/5 is above `TRIGGER_THRESHOLD`.
  - The D-pad uses the hat value (SDL convention: up = `(0, 1)`) only when none of the mapped D-pad buttons are pressed.
  - In calibration mode it skips all of this and assigns the first pressed button index to the next entry in `calibration_keys`.
- **The guided test** (`check_test_step`) reads the already-computed `self.state[step['id']]`, so calibration and the fallbacks apply automatically. The `btn` field in `TEST_SEQUENCE` is not used by the Python test logic.
- **Button maps:** `DEFAULT_BTN_MAP` is the W3C standard order above; the web version uses the same order. `ALTERNATIVE_MAP` is a layout seen on one specific controller. The "Düymə Xəritəsi" tab can edit the map, which is saved to `./mapping.json` (gitignored, relative to the working directory) and loaded automatically at startup.
- Rumble uses pygame's `Joystick.rumble`. Results can be exported to a TXT file.

### Web (`js/script.js`)
- The script is a single IIFE. DOM references are collected in `els`. It polls `navigator.getGamepads()[0]` in a `requestAnimationFrame` loop (`readGamepad` → `processButtons` / `processAxes` / `checkTestStep`).
- It uses the same constants and test flow as the Python app, but it has **no calibration or mapping editor**: it assumes the W3C standard Gamepad layout (D-pad 12-15, PS 16, Touchpad 17). `checkTestStep` reads the computed `state`, like the Python version.
- Vibration uses `gamepad.vibrationActuator.playEffect('dual-rumble', …)`.

When you change a feature, check whether the other version needs the same change, since the two versions are kept in sync by hand.

## Known limitation

The PS (Home) button may not show up on some systems because the OS captures it. This is expected and is not a bug.
