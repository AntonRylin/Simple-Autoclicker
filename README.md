# Simple Autoklicker

A lightweight, high-precision mouse click recorder and playback utility for Windows. Built with multiple monitors in mind, it captures exact mouse coordinates and timings across all active screens.

## Features

- **Global Hotkeys**: Control recording even while the application is minimized or other windows are focused.
- **Multi-Monitor Coordinate Sync**: Programmatically overrides Windows DPI virtualization to target correct physical pixels across all screens.
- **Accurate Delays**: Records exact delay times between clicks down to milliseconds.
- **Responsive Controls**: Instant stop playback interrupt capability.
- **Simple & Minimalist UI**: Flat, modern dark-themed dashboard.

## Installation

1. Make sure you have Python 3.10+ installed on your system.
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## How to Use

1. Launch the application:
   ```bash
   python simple_autoklicker.py
   ```
2. Press **`Ctrl + 1`** on your keyboard to start recording. The status will change to **Recording...**.
3. Perform the sequence of clicks anywhere on any of your screens. The wait times between your clicks will be automatically recorded.
4. Press **`Ctrl + 2`** to stop recording.
5. Control playback using the interface buttons or hotkey:
   - **Run Macro Once**: Plays back the click sequence one time.
   - **Run Infinitely**: Continuously loops the macro.
   - **Stop Macro** (or press **`Ctrl + 3`**): Stops playback immediately.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

