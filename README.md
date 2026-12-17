# Pimax SLAM Frame

A transparent, **click-through** Windows overlay that renders stationary, high-contrast visual tracking markers around the **iRacing** window to help stabilize **inside-out SLAM tracking** on a **Pimax VR headset** used with a **dynamic motion platform** in front of a large fixed display.

![How Pimax SLAM Frame Works](docs/how_it_works.jpg)

---

## Why This Tool?

On a motion simulator positioned in front of a large fixed TV or monitor, the headset's inside-out SLAM cameras see both the moving rig and the screen surface. When the screen shows a full-screen mirror of the moving game (or a low-contrast image), SLAM tracking can drift or briefly lose its anchor during rig motion.

**Pimax SLAM Frame** turns the outer area of your display into a **stationary reference frame** (asymmetric radial lines, crisp corners, and unique ArUco-style square markers) while cutting out a **transparent, click-through center window** so iRacing stays visible and clickable with your mouse.

> **Note:** This tool improves inside-out SLAM stability during motion, but it does not replace Lighthouse base stations for persistent room-origin alignment across separate play sessions.

---

## Features

- **Transparent, click-through center cutout**: iRacing stays visible and fully interactive with the mouse without losing focus.
- **3 high-contrast SLAM patterns**:
  - `SLAM Pro (Lines + Markers)` *(default)*
  - `High-contrast diagonal lines`
  - `Checkerboard + Markers`
- **Anti-glare brightness controls**: adjust pattern brightness (`20%`–`100%`) and dark background level (`0%`–`25%`) so the headset cameras do not clip or wash out.
- **4K / High-DPI ready UI**: scales automatically with Windows DPI, resizable settings window, and target-monitor selector for multi-monitor setups.
- **`rendererDX11OpenXR.ini` helper**:
  - Automatically locates the file (including OneDrive-redirected *Documents* folders).
  - Creates a one-time `.orig.bak` backup before the first edit and includes a one-click restore button.
  - Atomically updates only the 8 relevant `[Display]` keys while preserving all other sections, `; ...` comments, encoding, and line endings.
  - Includes **`Auto-update (when iRacing is closed)`** and a Win32 clipboard **`Copy .ini`** button.
- **Automatic OpenXR visibility**: monitors `iRacingSim64DX11.exe` / `iRacingSimDX11.exe` (ignores the `iRacingUI.exe` launcher) and loaded external OpenXR DLLs.
- **No black console window**: shipped as a `.pyw` script launched via `pythonw.exe`.
- **Dynamic system tray icon**: color-coded status dot near the clock, hover tooltip, and quick right-click menu.
- **On-frame hotkey badge**: `Menu : Ctrl + Alt + H` stays rendered inside the top border of the SLAM frame when the settings window is hidden.
- **Launch at Windows startup**: writes cleanly to the per-user registry (`HKCU`) with no admin privileges required.
- **Zero third-party dependencies**: uses only the Python standard library (`tkinter`, `ctypes`, `winreg`, `json`, etc.).

---

## Requirements

- **Windows 10 or Windows 11**
- **Python 3.6 or newer** (with `tkinter`, included by default with standard python.org and Microsoft Store installs)
- **No `pip` packages required**
- **iRacing** configured in **windowed** or **borderless** mode

---

## Recommended Repository Structure

```text
pimax-slam-frame/
├── pimax_slam_frame_v6_en.pyw   # Main script (GUI only, no console window)
├── docs/
│   └── how_it_works.jpg         # Diagram explaining the concept (optional)
├── README.md
└── LICENSE
```

*(On first run, the app creates `pimax_slam_config.json` in the same folder as the `.pyw` file.)*

---

## Installation

1. **Install Python 3** (if not already installed) from the **Microsoft Store** or [python.org](https://www.python.org/downloads/) (enable *Add Python to PATH* during setup).
2. **Download the script** from Releases or *Code → Download ZIP*, then extract **`pimax_slam_frame_v6_en.pyw`** into a permanent folder (for example `C:\SimTools\PimaxSlamFrame\`).
   > Avoid moving the folder later if you enable *Launch at Windows startup*.
3. **Run the app** by double-clicking **`pimax_slam_frame_v6_en.pyw`**.
   - The `.pyw` extension uses `pythonw.exe` so no black terminal window opens.
   - **If Windows asks how to open `.pyw` files**: choose *More apps → Look for another app on this PC*, select **`pythonw.exe`** (for Microsoft Store Python, usually `%LOCALAPPDATA%\Microsoft\WindowsApps\pythonw.exe`), and check *Always*.
   - **Desktop shortcut alternative**: create a shortcut pointing to:
     ```text
     pythonw.exe "C:\full\path\to\pimax_slam_frame_v6_en.pyw"
     ```

---

## Usage Guide

### 1. Adjust the SLAM Frame and iRacing Cutout

In **Pimax SLAM Frame v6 — Settings**:

- **Target display**: select the screen in front of your headset (`↻` refreshes after connecting a monitor).
- **SLAM pattern**: keep **`SLAM Pro (Lines + Markers)`** by default, or test the other two patterns.
- **Quick iRacing cutout size**:
  - `1280×720 (max markers)` — largest tracking border area
  - `1600×900`
  - `1920×1080 (recommended 4K)` — balanced mouse usability and SLAM coverage on a 4K display
  - `2560×1440` — larger window (ensure enough border width remains)
- **Fine tuning**:
  - `iRacing width (px)` / `iRacing height (px)`: exact center cutout dimensions.
  - `X offset (px)` / `Y offset (px)`: shift the cutout off-center if needed.
  - `Pattern brightness (%)`: aim for roughly ~55%–80% while checking in headset Passthrough (crisp edges, no bloom/glare).
  - `Dark background (%)`: gray/black fill level outside the patterns.
  - `Line thickness (px)` / `Pattern spacing (px)`: pattern density.

If Auto mode currently hides the frame, check **`Force preview`** temporarily while adjusting sliders on the desktop.

---

### 2. Configure `rendererDX11OpenXR.ini`

The app auto-detects `Documents\iRacing\rendererDX11OpenXR.ini` (including OneDrive redirection). If your file lives elsewhere, click **`Browse…`**.

1. **Close iRacing**.
2. Click **`Apply to .ini`** (or enable **`Auto-update (when iRacing is closed)`** so size/offset tweaks write automatically after a short debounce).
   - Only these 8 keys under `[Display]` are updated or added:
     ```ini
     fullScreen=0
     border=0
     windowedMaximized=0
     windowedAlignment=0
     windowedWidth=<width>
     windowedHeight=<height>
     windowedXPos=<x>
     windowedYPos=<y>
     ```
   - A one-time backup **`rendererDX11OpenXR.ini.orig.bak`** is created before the first write. Click **`Restore .bak`** anytime to revert.
3. To edit manually instead, click **`Copy .ini`** and paste the lines under `[Display]`.
4. If a windowed session opens misaligned, click **`Center iRacing window`** to snap it into the center cutout.

---

### 3. Automatic Display Mode (OpenXR)

Choose one of the 3 modes under **Automatic display (OpenXR)**:

| Mode | Behavior |
| :--- | :--- |
| **`Always visible`** | Keeps the frame visible whenever the app is running. |
| **`Auto: iRacing OpenXR`** *(recommended)* | Shows the frame only while `iRacingSim64DX11.exe` (or `iRacingSimDX11.exe`) is running **and** an external OpenXR DLL is loaded (PimaxXR / Pimax OpenXR, OpenXR-MotionCompensation / `xr_apilayer`, OpenXR Toolkit, SteamXR, Virtual Desktop, Oculus, etc.). |
| **`Auto: any iRacing Simulator`** | Shows the frame whenever iRacing Simulator runs (useful for custom OpenXR runtimes not matched by the strict filter). |

---

### 4. Launch at Windows Startup

- Check **`Launch at Windows startup`** in the main settings menu or from the system tray right-click menu.
- Registers `PimaxSlamFrame` under:
  ```text
  HKCU\Software\Microsoft\Windows\CurrentVersion\Run
  ```
  It also appears in **Task Manager → Startup apps**.
- For Microsoft Store Python installs, the script prefers the stable `%LOCALAPPDATA%\Microsoft\WindowsApps\pythonw.exe` alias so automatic Python updates do not break the startup path.
- Pair it with **`Show menu on startup`**:
  - **Checked**: opens the settings window on Windows sign-in.
  - **Unchecked**: starts minimized to the system tray in OpenXR standby mode.

---

### 5. System Tray Icon

When you click **`Hide (Ctrl+Alt+H)`** or press **`Ctrl + Alt + H`**, OpenXR monitoring keeps running in the background and the tray icon near the clock shows live status:

| Dot Color | Status |
| :--- | :--- |
| **Amber** | Waiting for iRacing OpenXR (standby) or iRacing running without OpenXR |
| **Green** | SLAM frame active (OpenXR / iRacing Simulator detected) |
| **Blue** | `Always visible` mode |
| **Yellow** | `Force preview` enabled, or iRacing running elevated (DLL access blocked) |

- **Hover**: shows the exact status tooltip.
- **Left-click** *(or double-click)*: toggle the settings menu.
- **Right-click**: quick menu (*Show/Hide menu*, *Force frame preview*, display mode switcher, *Center iRacing window*, *Launch at Windows startup*, *Quit Pimax SLAM Frame*).
- **Windows 11 tip**: if Windows tucks the icon inside the **`^`** overflow menu near the clock, drag it directly onto the taskbar to keep it visible.

> **Important:** Use **`Hide (Ctrl+Alt+H)`** to hide the menu while staying in standby. Clicking **`Quit`** (or the window close `×` button) exits the program completely.

---

## Keyboard Shortcuts

| Tool | Shortcut | Action |
| :--- | :--- | :--- |
| **Pimax SLAM Frame** | `Ctrl + Alt + H` | Show / hide the settings menu *(also displayed in the top SLAM border)* |
| **OXRMC** *(defaults)* | `Ctrl + Ins` | Toggle motion compensation on/off |
| **OXRMC** *(defaults)* | `Ctrl + Del` | Calibrate neutral pose |
| **OXRMC** *(defaults)* | `Ctrl + Shift + Home` / `End` | Lock / release reference pose (COR) |
| **OXRMC** *(defaults)* | `Ctrl + Shift + S` | Save OXRMC config |
| **OXRMC** *(defaults)* | `Ctrl + D` | Toggle 3D overlay marker |

---

## Generated Files

- `pimax_slam_config.json` *(next to the `.pyw`)*: saves monitor selection, dimensions, offsets, pattern, visual levels, auto mode, and `.ini` path.
- `rendererDX11OpenXR.ini.orig.bak` *(inside your iRacing folder)*: one-time backup created before the first edit.
- `pimax_slam_error.log` *(next to the `.pyw`, only created on error)*: diagnostic traceback log.

---

## Troubleshooting

- **A black terminal window opens on launch**: make sure you launch the **`.pyw`** file with **`pythonw.exe`** rather than `python.exe`.
- **`Auto: iRacing OpenXR` says *"admin required for DLLs"***: iRacing is running elevated while Pimax SLAM Frame is not. Windows blocks non-admin DLL inspection, so the frame falls back to showing whenever iRacing Simulator runs. Run the script as administrator if you want strict OpenXR filtering.
- **`Auto: iRacing OpenXR` stays on *"iRacing active without OpenXR"* while VR is running**: switch temporarily to **`Auto: any iRacing Simulator`**, check the DLL name shown in parentheses, and add it to `OPENXR_RUNTIME_TOKENS` in the script (or open an issue).
- **Startup option warns about another path/version**: if you moved or renamed `pimax_slam_frame_v6_en.pyw`, uncheck and re-check **`Launch at Windows startup`** to refresh the registry path.
- **OLED displays**: avoid displaying bright static patterns for long periods between sessions (use **`Auto: iRacing OpenXR`** and lower **`Pattern brightness (%)`**).

---

## Security & Uninstall

- **Fully local**: no network access, no telemetry, no third-party dependencies.
- **To uninstall**:
  1. Uncheck **`Launch at Windows startup`** (removes `PimaxSlamFrame` from `HKCU\...\Run` and `StartupApproved\Run`).
  2. Click **`Restore .bak`** if you want to revert `rendererDX11OpenXR.ini`.
  3. Quit the app and delete the folder containing `pimax_slam_frame_v6_en.pyw` and `pimax_slam_config.json`.

---

## License

Add your preferred license (for example, [MIT](LICENSE)).
