import ctypes
from ctypes import wintypes
import json
import math
import os
import queue
import random
import re
import shutil
import threading
import sys
import time
import traceback
if sys.platform == "win32":
    import winreg
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# --- Enable per-monitor Windows DPI awareness (sharp on 4K / 98" displays) ---
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

# --- Win32 Constants ---
TRANS_COLOR = "#010203"  # Color key made fully transparent (never used in patterns)
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
HWND_TOPMOST = -1
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SW_RESTORE = 9

VK_CONTROL = 0x11
VK_MENU = 0x12  # Alt
VK_H = 0x48

# System tray icon & window icon
WM_NULL = 0x0000
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_SETICON = 0x0080
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_APP = 0x8000
WM_TRAYICON = WM_APP + 1
WM_TRAY_UPDATE = WM_APP + 2
WM_TRAY_STOP = WM_APP + 3
WM_TRAY_BALLOON = WM_APP + 4

ICON_SMALL = 0
ICON_BIG = 1
WS_POPUP = 0x80000000

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010
NIIF_INFO = 0x00000001
NIIF_NOSOUND = 0x00000010

MF_STRING = 0x00000000
MF_CHECKED = 0x00000008
MF_SEPARATOR = 0x00000800
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100
TPM_BOTTOMALIGN = 0x0020
BI_RGB = 0
DIB_RGB_COLORS = 0

# Context menu command IDs (right-click on system tray icon)
TRAY_CMD_TOGGLE = 1001
TRAY_CMD_PREVIEW = 1002
TRAY_CMD_MODE_ALWAYS = 1010
TRAY_CMD_MODE_OPENXR = 1011
TRAY_CMD_MODE_IRACING = 1012
TRAY_CMD_CENTER_IRACING = 1020
TRAY_CMD_STARTUP = 1030
TRAY_CMD_QUIT = 1099

# Windows auto-start (HKCU — no administrator privileges required)
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_APPROVED_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
RUN_VALUE_NAME = "PimaxSlamFrame"

# Clipboard & global memory
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

# Process / module snapshots
TH32CS_SNAPPROCESS = 0x00000002
TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
MAX_PATH = 260
MAX_MODULE_NAME32 = 255
CSIDL_PERSONAL = 5

# Automatic display modes
DISPLAY_MODE_ALWAYS = "Always visible"
DISPLAY_MODE_OPENXR = "Auto: iRacing OpenXR"
DISPLAY_MODE_IRACING = "Auto: any iRacing Simulator"
DISPLAY_MODES = [DISPLAY_MODE_ALWAYS, DISPLAY_MODE_OPENXR, DISPLAY_MODE_IRACING]

# Target iRacing 3D simulation engine (not the iRacingUI.exe launcher)
IRACING_SIM_EXES = {"iracingsim64dx11.exe", "iracingsimdx11.exe"}

# DLL name tokens confirming an OpenXR runtime or API layer is loaded
OPENXR_RUNTIME_TOKENS = (
    "xr_apilayer",
    "motioncompensation",
    "motion_compensation",
    "oxrmc",
    "pimaxxr",
    "pimax_openxr",
    "pimax-openxr",
    "openxr_pimax",
    "openxr-toolkit",
    "openxr_toolkit",
    "oxrtk",
    "steamxr",
    "virtualdesktop-openxr",
    "vd_openxr",
    "oculus_openxr",
    "openxr_runtime",
    "openxr_monado",
    "wmr_openxr",
)

CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "pimax_slam_config.json"
)

INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

if sys.platform == "win32":
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    kernel32 = ctypes.windll.kernel32
    shell32 = ctypes.windll.shell32

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", RECT),
            ("rcWork", RECT),
            ("dwFlags", wintypes.DWORD),
            ("szDevice", wintypes.WCHAR * 32),
        ]

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * MAX_PATH),
        ]

    class MODULEENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("th32ModuleID", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("GlblcntUsage", wintypes.DWORD),
            ("ProccntUsage", wintypes.DWORD),
            ("modBaseAddr", ctypes.c_void_p),
            ("modBaseSize", wintypes.DWORD),
            ("hModule", wintypes.HMODULE),
            ("szModule", wintypes.WCHAR * (MAX_MODULE_NAME32 + 1)),
            ("szExePath", wintypes.WCHAR * MAX_PATH),
        ]

    MONITORENUMPROC = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(RECT), wintypes.LPARAM
    )
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND

    if ctypes.sizeof(ctypes.c_void_p) == 8:
        _get_long = user32.GetWindowLongPtrW
        _set_long = user32.SetWindowLongPtrW
        _long_type = ctypes.c_ssize_t
    else:
        _get_long = user32.GetWindowLongW
        _set_long = user32.SetWindowLongW
        _long_type = ctypes.c_long

    _get_long.argtypes = [wintypes.HWND, ctypes.c_int]
    _get_long.restype = _long_type
    _set_long.argtypes = [wintypes.HWND, ctypes.c_int, _long_type]
    _set_long.restype = _long_type

    user32.SetWindowPos.argtypes = [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    gdi32.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi32.GetDeviceCaps.restype = ctypes.c_int

    # Win32 clipboard API (reliable and persistent even after the script exits)
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL

    # Win32 snapshots for detecting iRacing and loaded OpenXR DLLs
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32FirstW.restype = wintypes.BOOL
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32NextW.restype = wintypes.BOOL
    kernel32.Module32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
    kernel32.Module32FirstW.restype = wintypes.BOOL
    kernel32.Module32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
    kernel32.Module32NextW.restype = wintypes.BOOL

    shell32.SHGetFolderPathW.argtypes = [
        wintypes.HWND, ctypes.c_int, wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR
    ]
    shell32.SHGetFolderPathW.restype = ctypes.c_long

    class POINT(ctypes.Structure):
        _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", wintypes.BYTE * 8),
        ]

    class MSG(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("message", wintypes.UINT),
            ("wParam", wintypes.WPARAM),
            ("lParam", wintypes.LPARAM),
            ("time", wintypes.DWORD),
            ("pt", POINT),
        ]

    WNDPROC = ctypes.WINFUNCTYPE(
        ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    )

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.UINT),
            ("style", wintypes.UINT),
            ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int),
            ("cbWndExtra", ctypes.c_int),
            ("hInstance", wintypes.HINSTANCE),
            ("hIcon", wintypes.HICON),
            ("hCursor", wintypes.HANDLE),
            ("hbrBackground", wintypes.HBRUSH),
            ("lpszMenuName", wintypes.LPCWSTR),
            ("lpszClassName", wintypes.LPCWSTR),
            ("hIconSm", wintypes.HICON),
        ]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("hWnd", wintypes.HWND),
            ("uID", wintypes.UINT),
            ("uFlags", wintypes.UINT),
            ("uCallbackMessage", wintypes.UINT),
            ("hIcon", wintypes.HICON),
            ("szTip", wintypes.WCHAR * 128),
            ("dwState", wintypes.DWORD),
            ("dwStateMask", wintypes.DWORD),
            ("szInfo", wintypes.WCHAR * 256),
            ("uVersion", wintypes.UINT),
            ("szInfoTitle", wintypes.WCHAR * 64),
            ("dwInfoFlags", wintypes.DWORD),
            ("guidItem", GUID),
            ("hBalloonIcon", wintypes.HICON),
        ]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    class ICONINFO(ctypes.Structure):
        _fields_ = [
            ("fIcon", wintypes.BOOL),
            ("xHotspot", wintypes.DWORD),
            ("yHotspot", wintypes.DWORD),
            ("hbmMask", wintypes.HBITMAP),
            ("hbmColor", wintypes.HBITMAP),
        ]

    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE

    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.DefWindowProcW.restype = ctypes.c_ssize_t
    user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    user32.RegisterClassExW.restype = wintypes.ATOM
    user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
    user32.UnregisterClassW.restype = wintypes.BOOL
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
    ]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.DestroyWindow.restype = wintypes.BOOL
    user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
    user32.DispatchMessageW.restype = ctypes.c_ssize_t
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.PostQuitMessage.restype = None
    user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
    user32.RegisterWindowMessageW.restype = wintypes.UINT
    user32.CreatePopupMenu.argtypes = []
    user32.CreatePopupMenu.restype = wintypes.HMENU
    user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
    user32.AppendMenuW.restype = wintypes.BOOL
    user32.DestroyMenu.argtypes = [wintypes.HMENU]
    user32.DestroyMenu.restype = wintypes.BOOL
    user32.TrackPopupMenu.argtypes = [
        wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, wintypes.HWND, wintypes.LPRECT,
    ]
    user32.TrackPopupMenu.restype = wintypes.UINT
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.CreateIconIndirect.argtypes = [ctypes.POINTER(ICONINFO)]
    user32.CreateIconIndirect.restype = wintypes.HICON
    user32.DestroyIcon.argtypes = [wintypes.HICON]
    user32.DestroyIcon.restype = wintypes.BOOL

    gdi32.CreateDIBSection.argtypes = [
        wintypes.HDC, ctypes.c_void_p, wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
    ]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP
    gdi32.CreateBitmap.argtypes = [ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    gdi32.CreateBitmap.restype = wintypes.HBITMAP
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL

    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
    shell32.Shell_NotifyIconW.restype = wintypes.BOOL

    try:
        user32.GetDpiForWindow.argtypes = [wintypes.HWND]
        user32.GetDpiForWindow.restype = wintypes.UINT
    except AttributeError:
        pass
    try:
        user32.GetDpiForSystem.argtypes = []
        user32.GetDpiForSystem.restype = wintypes.UINT
    except AttributeError:
        pass


# --- Clipboard, .ini File & OpenXR Detection Utilities ---
def copy_text_to_clipboard_win32(text, hwnd=None):
    """Copies text directly via Win32 CF_UNICODETEXT (persists after exit)."""
    if sys.platform != "win32":
        return False
    raw = (text + "\x00").encode("utf-16-le")
    opened = False
    for _ in range(6):
        if user32.OpenClipboard(hwnd):
            opened = True
            break
        time.sleep(0.025)
    if not opened and hwnd is not None:
        for _ in range(3):
            if user32.OpenClipboard(None):
                opened = True
                break
            time.sleep(0.025)
    if not opened:
        return False

    hmem = None
    try:
        if not user32.EmptyClipboard():
            return False
        hmem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(raw))
        if not hmem:
            return False
        ptr = kernel32.GlobalLock(hmem)
        if not ptr:
            return False
        try:
            ctypes.memmove(ptr, raw, len(raw))
        finally:
            kernel32.GlobalUnlock(hmem)
        if not user32.SetClipboardData(CF_UNICODETEXT, hmem):
            return False
        # Success: Windows owns hmem now; do not call GlobalFree
        hmem = None
        return True
    finally:
        if hmem:
            kernel32.GlobalFree(hmem)
        user32.CloseClipboard()


def find_default_iracing_ini():
    """Searches for rendererDX11OpenXR.ini in Documents (including OneDrive redirection)."""
    candidates = []
    if sys.platform == "win32":
        buf = ctypes.create_unicode_buffer(MAX_PATH)
        if shell32.SHGetFolderPathW(None, CSIDL_PERSONAL, None, 0, buf) == 0 and buf.value:
            candidates.append(os.path.join(buf.value, "iRacing", "rendererDX11OpenXR.ini"))
    home = os.path.expanduser("~")
    candidates.append(os.path.join(home, "Documents", "iRacing", "rendererDX11OpenXR.ini"))
    candidates.append(os.path.join(home, "OneDrive", "Documents", "iRacing", "rendererDX11OpenXR.ini"))
    onedrive = os.environ.get("ONEDRIVE")
    if onedrive:
        candidates.append(os.path.join(onedrive, "Documents", "iRacing", "rendererDX11OpenXR.ini"))

    seen = set()
    for path in candidates:
        norm = os.path.normcase(os.path.abspath(path))
        if norm in seen:
            continue
        seen.add(norm)
        if os.path.isfile(path):
            return path
    return candidates[0] if candidates else ""


_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*(?:;.*)?$")
_KV_RE = re.compile(r"^(\s*)([A-Za-z0-9_]+)(\s*=\s*)([^;\r\n]*?)(\s*(?:;.*)?)$")


def patch_ini_section(content, section_name, updates, default_newline="\r\n"):
    """
    Updates only the requested keys in [section_name], preserving
    other sections, inline comments ('; ...'), alignment, and line endings.
    Returns (new_content, modified_or_added_key_count).
    """
    newline = "\r\n" if "\r\n" in content else ("\n" if "\n" in content else default_newline)
    lines = content.splitlines(keepends=True)
    had_trailing_nl = content.endswith(("\r\n", "\n"))

    target_lower = section_name.lower()
    updates_lower = {k.lower(): (k, str(v)) for k, v in updates.items()}
    found_keys = set()

    in_target = False
    section_found = False
    insert_idx = len(lines)
    last_nonblank_in_target = None
    changed_count = 0

    for i, raw_line in enumerate(lines):
        if raw_line.endswith("\r\n"):
            body, eol = raw_line[:-2], "\r\n"
        elif raw_line.endswith("\n"):
            body, eol = raw_line[:-1], "\n"
        else:
            body, eol = raw_line, ""

        sec_match = _SECTION_RE.match(body)
        if sec_match:
            if in_target:
                insert_idx = (last_nonblank_in_target + 1) if last_nonblank_in_target is not None else i
                in_target = False
            if sec_match.group(1).strip().lower() == target_lower:
                in_target = True
                section_found = True
                last_nonblank_in_target = i
            continue

        if in_target:
            if body.strip():
                last_nonblank_in_target = i
            kv_match = _KV_RE.match(body)
            if kv_match:
                key_name = kv_match.group(2)
                key_l = key_name.lower()
                if key_l in updates_lower:
                    found_keys.add(key_l)
                    new_val = updates_lower[key_l][1]
                    old_val = kv_match.group(4)
                    if old_val != new_val:
                        new_body = (
                            f"{kv_match.group(1)}{key_name}{kv_match.group(3)}"
                            f"{new_val}{kv_match.group(5)}"
                        )
                        lines[i] = new_body + eol
                        changed_count += 1

    if in_target and last_nonblank_in_target is not None:
        insert_idx = last_nonblank_in_target + 1

    missing_lines = []
    for key_l, (orig_key, val) in updates_lower.items():
        if key_l not in found_keys:
            missing_lines.append(f"{orig_key}={val}{newline}")
            changed_count += 1

    if section_found:
        if missing_lines:
            # Add a newline if the preceding line does not end with one
            if insert_idx > 0 and not lines[insert_idx - 1].endswith(("\r\n", "\n")):
                lines[insert_idx - 1] += newline
            lines[insert_idx:insert_idx] = missing_lines
    else:
        if lines and not lines[-1].endswith(("\r\n", "\n")):
            lines[-1] += newline
        if lines and lines[-1].strip():
            lines.append(newline)
        lines.append(f"[{section_name}]{newline}")
        lines.extend(missing_lines)

    result = "".join(lines)
    if had_trailing_nl and not result.endswith(("\r\n", "\n")):
        result += newline
    return result, changed_count


def read_text_preserve_encoding(path):
    """Reads a Windows .ini file, detecting UTF-8-BOM / UTF-8 / CP1252."""
    raw = open(path, "rb").read()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace"), "cp1252"


def write_iracing_renderer_ini(path, updates):
    """Backs up to .orig.bak once, then atomically updates [Display]."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"File not found: {path}")

    bak_path = path + ".orig.bak"
    if not os.path.exists(bak_path):
        shutil.copy2(path, bak_path)

    content, enc = read_text_preserve_encoding(path)
    new_content, changed = patch_ini_section(content, "Display", updates)
    if changed == 0:
        return False, bak_path

    tmp_path = path + ".pimax_slam_tmp"
    try:
        with open(tmp_path, "wb") as f:
            f.write(new_content.encode(enc))
        os.replace(tmp_path, path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    return True, bak_path


def classify_modules_for_openxr(modules):
    """
    Accepts a list of (module_name_lower, module_path_lower) tuples.
    Retourne (is_openxr: bool, detail: str).
    """
    loader_seen = False
    for mod_name, mod_path in modules:
        # Clearly identified OpenXR runtime or API layer
        for token in OPENXR_RUNTIME_TOKENS:
            if token in mod_name or token in mod_path:
                return True, f"OpenXR active ({mod_name})"
        # Any DLL containing 'openxr' loaded OUTSIDE the iRacing directory
        if "openxr" in mod_name or "openxr" in mod_path:
            in_iracing_dir = "\\iracing\\" in mod_path or "/iracing/" in mod_path
            if not in_iracing_dir:
                return True, f"OpenXR active ({mod_name})"
            loader_seen = True
    if loader_seen:
        return False, "openxr_loader only (no active runtime)"
    return False, "no OpenXR module detected"


def find_iracing_sim_pids():
    """Returns running PIDs for iRacingSim64DX11.exe / iRacingSimDX11.exe."""
    if sys.platform != "win32":
        return []
    pids = []
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == INVALID_HANDLE_VALUE:
        return pids
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() in IRACING_SIM_EXES:
                pids.append(int(entry.th32ProcessID))
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return pids


def inspect_iracing_openxr_state():
    """
    Retourne un tuple (state, detail) :
      - ("absent", ...)            : iRacing Simulator is not running
      - ("openxr", ...)            : iRacing Simulator is running with OpenXR active
      - ("non_openxr", ...)        : iRacing Simulator is running without external OpenXR modules
      - ("iracing_no_access", ...) : iRacing is running but DLL access was denied (admin)
    """
    pids = find_iracing_sim_pids()
    if not pids:
        return "absent", "En attente d'iRacing OpenXR…"

    access_denied = False
    last_detail = ""
    for pid in pids:
        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
        if not snap or snap == INVALID_HANDLE_VALUE:
            access_denied = True
            continue
        modules = []
        try:
            me = MODULEENTRY32W()
            me.dwSize = ctypes.sizeof(MODULEENTRY32W)
            ok = kernel32.Module32FirstW(snap, ctypes.byref(me))
            while ok:
                modules.append((me.szModule.lower(), me.szExePath.lower()))
                ok = kernel32.Module32NextW(snap, ctypes.byref(me))
        finally:
            kernel32.CloseHandle(snap)

        is_xr, detail = classify_modules_for_openxr(modules)
        if is_xr:
            return "openxr", detail
        last_detail = detail

    if access_denied:
        return "iracing_no_access", "iRacing active (DLLs protected — admin required to filter)"
    return "non_openxr", f"iRacing active without OpenXR ({last_detail})"


def get_system_dpi(win=None):
    if sys.platform == "win32":
        if win is not None:
            try:
                hwnd = get_hwnd(win)
                dpi = user32.GetDpiForWindow(hwnd)
                if dpi >= 72:
                    return float(dpi)
            except Exception:
                pass
        try:
            dpi = user32.GetDpiForSystem()
            if dpi >= 72:
                return float(dpi)
        except Exception:
            pass
        try:
            hdc = user32.GetDC(None)
            if hdc:
                dpi = gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
                user32.ReleaseDC(None, hdc)
                if dpi >= 72:
                    return float(dpi)
        except Exception:
            pass
    if win is not None:
        try:
            return float(win.winfo_fpixels("1i"))
        except Exception:
            pass
    return 96.0


def get_monitors():
    monitors = []
    if sys.platform == "win32":
        def cb(hmon, hdc, lprc, data):
            info = MONITORINFOEXW()
            info.cbSize = ctypes.sizeof(MONITORINFOEXW)
            if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
                r = info.rcMonitor
                w = r.right - r.left
                h = r.bottom - r.top
                primary = bool(info.dwFlags & 1)
                monitors.append({
                    "label": f"{info.szDevice} ({w}×{h}{' - Primary' if primary else ''})",
                    "x": r.left,
                    "y": r.top,
                    "w": w,
                    "h": h,
                    "primary": primary,
                })
            return True

        proc = MONITORENUMPROC(cb)
        user32.EnumDisplayMonitors(None, None, proc, 0)
        monitors.sort(key=lambda m: (not m["primary"], m["x"], m["y"]))

    if not monitors:
        monitors.append({"label": "Primary (1920×1080)", "x": 0, "y": 0, "w": 1920, "h": 1080, "primary": True})
    return monitors


def get_hwnd(win):
    win.update_idletasks()
    wid = win.winfo_id()
    parent = user32.GetParent(wid)
    return parent if parent else wid


def fmt_geom(w, h, x, y):
    sx = f"+{x}" if x >= 0 else str(x)
    sy = f"+{y}" if y >= 0 else str(y)
    return f"{w}x{h}{sx}{sy}"


def hex_gray(pct):
    v = max(0, min(255, int(round(pct * 2.55))))
    return f"#{v:02x}{v:02x}{v:02x}"


# --- Dynamic Icon Generation (Zero External Dependencies) & Windows System Tray ---
STATUS_DOT_COLORS = {
    "standby": (245, 158, 11),   # Amber: waiting for iRacing OpenXR
    "active": (34, 197, 94),     # Green: SLAM frame active
    "always": (59, 130, 246),    # Blue: always-visible mode
    "preview": (250, 204, 21),   # Yellow: forced preview / admin required
}


# --- Windows Auto-Start (HKCU\...\Run Registry Key) ---
def _win_join_path(base, *parts):
    if "\\" in base:
        return base.rstrip("\\/") + "\\" + "\\".join(parts)
    return os.path.join(base, *parts)


def resolve_pythonw_executable(sys_exe=None, which_fn=None, isfile_fn=None, env=None, frozen=None):
    """
    Finds the best pythonw.exe executable (no console window).
    For Microsoft Store Python (Program Files\WindowsApps\...), prefers the
    stable %LOCALAPPDATA%\Microsoft\WindowsApps\pythonw.exe alias so automatic
    Store updates do not break the startup command.
    """
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if sys_exe is None:
        sys_exe = sys.executable
    if which_fn is None:
        which_fn = shutil.which
    if isfile_fn is None:
        isfile_fn = os.path.isfile
    if env is None:
        env = os.environ

    if frozen:
        return os.path.abspath(sys_exe)

    exe_lower = sys_exe.lower().replace("/", "\\")
    local_app_data = env.get("LOCALAPPDATA", "")

    # Microsoft Store Python: prefer the per-user WindowsApps alias
    if "\\program files\\windowsapps\\" in exe_lower or "\\windowsapps\\" in exe_lower:
        if local_app_data:
            alias_path = _win_join_path(local_app_data, "Microsoft", "WindowsApps", "pythonw.exe")
            if isfile_fn(alias_path):
                return alias_path
        found = which_fn("pythonw.exe") or which_fn("pythonw")
        if found:
            return found

    # Already running pythonw.exe?
    base_lower = exe_lower.rsplit("\\", 1)[-1]
    if base_lower in ("pythonw.exe", "pythonw3.exe"):
        return sys_exe

    # pythonw.exe next to python.exe (standard python.org / venv install)
    parent = sys_exe.replace("/", "\\").rsplit("\\", 1)[0] if "\\" in sys_exe else os.path.dirname(sys_exe)
    sibling = _win_join_path(parent, "pythonw.exe")
    if isfile_fn(sibling):
        return sibling

    found = which_fn("pythonw.exe") or which_fn("pythonw")
    if found:
        return found

    return sys_exe


def build_windows_startup_command(script_path=None, pythonw_exe=None, frozen=None):
    """Builds the quoted startup command for HKCU\...\Run."""
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    exe = pythonw_exe if pythonw_exe else resolve_pythonw_executable(frozen=frozen)
    if frozen and script_path is None:
        return f'"{os.path.abspath(exe)}"'
    script = os.path.abspath(script_path or __file__)
    return f'"{exe}" "{script}"'


def parse_startup_command_matches(cmd_value, script_path):
    """Checks whether an existing Run registry value launches this script."""
    if not cmd_value:
        return False
    target = os.path.normcase(os.path.abspath(script_path))
    target_slash = target.replace("\\", "/")
    cmd_norm = os.path.normcase(str(cmd_value).strip())
    cmd_slash = cmd_norm.replace("\\", "/")
    if f'"{target}"' in cmd_norm or f'"{target_slash}"' in cmd_slash:
        return True
    if cmd_norm == target or cmd_norm.endswith(" " + target):
        return True
    if cmd_slash == target_slash or cmd_slash.endswith(" " + target_slash):
        return True
    return False


def get_windows_startup_status(script_path=None, reg_module=None):
    """
    Reads the current state from the Windows registry:
      - ("enabled", cmd)             : enabled for this script
      - ("disabled_by_taskmgr", cmd) : present but disabled in Task Manager
      - ("other_version", cmd)       : present but points to another file/version
      - ("disabled", None)           : not configured
      - ("unsupported", None)        : non-Windows platform
    """
    if reg_module is None:
        if sys.platform != "win32":
            return "unsupported", None
        reg_module = winreg

    target_script = os.path.abspath(script_path or __file__)
    cmd_val = None
    try:
        with reg_module.OpenKey(reg_module.HKEY_CURRENT_USER, RUN_REG_PATH, 0, reg_module.KEY_READ) as key:
            cmd_val, _ = reg_module.QueryValueEx(key, RUN_VALUE_NAME)
    except FileNotFoundError:
        return "disabled", None
    except OSError:
        return "disabled", None

    if not cmd_val or not str(cmd_val).strip():
        return "disabled", None

    if not parse_startup_command_matches(cmd_val, target_script):
        return "other_version", str(cmd_val)

    # Check whether the user disabled it in Task Manager -> Startup apps
    try:
        with reg_module.OpenKey(reg_module.HKEY_CURRENT_USER, STARTUP_APPROVED_REG_PATH, 0, reg_module.KEY_READ) as key:
            data, _ = reg_module.QueryValueEx(key, RUN_VALUE_NAME)
            if data and len(data) >= 1 and (data[0] & 0x01) == 1:
                return "disabled_by_taskmgr", str(cmd_val)
    except (FileNotFoundError, OSError, TypeError):
        pass

    return "enabled", str(cmd_val)


def set_windows_startup(enabled, script_path=None, pythonw_exe=None, reg_module=None):
    """
    Enables or disables launching automatically at Windows sign-in
    via HKCU\Software\Microsoft\Windows\CurrentVersion\Run (no admin needed).
    """
    if reg_module is None:
        if sys.platform != "win32":
            raise RuntimeError("This option is only available on Windows.")
        reg_module = winreg

    if enabled:
        cmd = build_windows_startup_command(script_path=script_path, pythonw_exe=pythonw_exe)
        with reg_module.CreateKeyEx(
            reg_module.HKEY_CURRENT_USER, RUN_REG_PATH, 0, reg_module.KEY_SET_VALUE
        ) as key:
            reg_module.SetValueEx(key, RUN_VALUE_NAME, 0, reg_module.REG_SZ, cmd)
        # Clear any leftover Task Manager disabled override
        try:
            with reg_module.OpenKey(
                reg_module.HKEY_CURRENT_USER, STARTUP_APPROVED_REG_PATH, 0, reg_module.KEY_SET_VALUE
            ) as key:
                reg_module.DeleteValue(key, RUN_VALUE_NAME)
        except (FileNotFoundError, OSError):
            pass
        return True, cmd

    # Disable: remove values from both Run and StartupApproved\Run
    for subkey in (RUN_REG_PATH, STARTUP_APPROVED_REG_PATH):
        try:
            with reg_module.OpenKey(reg_module.HKEY_CURRENT_USER, subkey, 0, reg_module.KEY_SET_VALUE) as key:
                reg_module.DeleteValue(key, RUN_VALUE_NAME)
        except (FileNotFoundError, OSError):
            pass
    return False, None


def compute_tray_status(display_mode, force_preview, xr_state):
    """Returns (status_key, short_tooltip) for the current OpenXR standby state."""
    if force_preview:
        return "preview", "Pimax SLAM Frame v6 — Forced preview"
    if display_mode == DISPLAY_MODE_ALWAYS:
        return "always", "Pimax SLAM Frame v6 — Always visible"
    if display_mode == DISPLAY_MODE_OPENXR:
        if xr_state == "openxr":
            return "active", "Pimax SLAM Frame v6 — Active (OpenXR)"
        if xr_state == "iracing_no_access":
            return "preview", "Pimax SLAM Frame v6 — iRacing active (admin required for DLLs)"
        if xr_state == "non_openxr":
            return "standby", "Pimax SLAM Frame v6 — Standby (iRacing without OpenXR)"
        return "standby", "Pimax SLAM Frame v6 — Waiting for iRacing OpenXR…"
    # DISPLAY_MODE_IRACING
    if xr_state != "absent":
        return "active", "Pimax SLAM Frame v6 — Active (iRacing Simulator)"
    return "standby", "Pimax SLAM Frame v6 — Waiting for iRacing…"


def _blend_pixel(dst, src_rgb, alpha):
    if alpha <= 0.0:
        return dst
    a = min(1.0, max(0.0, alpha))
    sr, sg, sb = src_rgb
    dr, dg, db, da = dst
    out_a = a + da * (1.0 - a)
    if out_a <= 0.0:
        return (0.0, 0.0, 0.0, 0.0)
    out_r = (sr * a + dr * da * (1.0 - a)) / out_a
    out_g = (sg * a + dg * da * (1.0 - a)) / out_a
    out_b = (sb * a + db * da * (1.0 - a)) / out_a
    return (out_r, out_g, out_b, out_a)


def _rounded_rect_sdf(x, y, cx, cy, hw, hh, r):
    dx = abs(x - cx) - (hw - r)
    dy = abs(y - cy) - (hh - r)
    outside = math.hypot(max(dx, 0.0), max(dy, 0.0))
    inside = min(max(dx, dy), 0.0)
    return outside + inside - r


def render_slam_icon_bgra_bottom_up(size, status_key="standby"):
    """
    Draws an antialiased RGBA icon (mini SLAM frame + colored status dot),
    converted to premultiplied bottom-up BGRA for CreateDIBSection / CreateIconIndirect.
    """
    dot_rgb = STATUS_DOT_COLORS.get(status_key, STATUS_DOT_COLORS["standby"])
    bg_rgb = (18, 22, 30)
    frame_rgb = (229, 231, 235)
    ring_rgb = (10, 12, 16)
    corner_rgb = (156, 163, 175)

    inv = 32.0 / float(size)
    rows = []
    for py in range(size):
        y = (py + 0.5) * inv
        row = bytearray()
        for px in range(size):
            x = (px + 0.5) * inv
            pix = (0.0, 0.0, 0.0, 0.0)

            # Dark rounded-square background
            d_bg = _rounded_rect_sdf(x, y, 16.0, 16.0, 14.5, 14.5, 5.0)
            cov_bg = max(0.0, min(1.0, 0.5 - d_bg))
            pix = _blend_pixel(pix, bg_rgb, cov_bg)

            # High-contrast SLAM frame border
            d_out = _rounded_rect_sdf(x, y, 16.0, 16.0, 11.2, 11.2, 2.0)
            d_in = _rounded_rect_sdf(x, y, 16.0, 16.0, 7.2, 7.2, 0.8)
            cov_frame = max(0.0, min(1.0, 0.5 - d_out)) * max(0.0, min(1.0, d_in + 0.5))
            pix = _blend_pixel(pix, frame_rgb, cov_frame)

            # Small inner corner squares (fiducial motif)
            for mx, my in ((10.6, 10.6), (21.4, 10.6), (10.6, 21.4)):
                d_m = max(abs(x - mx) - 1.5, abs(y - my) - 1.5)
                cov_m = max(0.0, min(1.0, 0.5 - d_m))
                pix = _blend_pixel(pix, corner_rgb, cov_m * 0.9)

            # Bottom-right status dot (dark ring for light/dark taskbar contrast)
            d_dot = math.hypot(x - 23.0, y - 23.0)
            cov_ring = max(0.0, min(1.0, 8.2 - d_dot))
            pix = _blend_pixel(pix, ring_rgb, cov_ring)
            cov_dot = max(0.0, min(1.0, 6.2 - d_dot))
            pix = _blend_pixel(pix, dot_rgb, cov_dot)

            r, g, b, a = pix
            ai = max(0, min(255, int(round(a * 255.0))))
            ri = max(0, min(255, int(round(r * a))))
            gi = max(0, min(255, int(round(g * a))))
            bi = max(0, min(255, int(round(b * a))))
            row.extend((bi, gi, ri, ai))
        rows.append(bytes(row))

    # Bottom-up row order required by CreateDIBSection when biHeight > 0
    return b"".join(reversed(rows))


def create_hicon_for_status(size, status_key):
    """Creates a 32-bit alpha Win32 HICON from the generated BGRA buffer."""
    if sys.platform != "win32":
        return None
    bgra = render_slam_icon_bgra_bottom_up(size, status_key)
    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth = size
    bmi.biHeight = size  # positif = bottom-up
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = BI_RGB
    bmi.biSizeImage = len(bgra)

    bits_ptr = ctypes.c_void_p()
    hdc = user32.GetDC(None)
    hcolor = None
    hmask = None
    try:
        hcolor = gdi32.CreateDIBSection(
            hdc, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits_ptr), None, 0
        )
        if not hcolor or not bits_ptr.value:
            return None
        ctypes.memmove(bits_ptr.value, bgra, len(bgra))

        # Zeroed 1-bpp AND mask so Windows uses the 32-bit alpha channel cleanly
        row_bytes = ((size + 15) // 16) * 2
        mask_data = bytes(row_bytes * size)
        hmask = gdi32.CreateBitmap(size, size, 1, 1, mask_data)
        if not hmask:
            return None

        info = ICONINFO()
        info.fIcon = True
        info.xHotspot = 0
        info.yHotspot = 0
        info.hbmMask = hmask
        info.hbmColor = hcolor
        return user32.CreateIconIndirect(ctypes.byref(info))
    finally:
        if hcolor:
            gdi32.DeleteObject(hcolor)
        if hmask:
            gdi32.DeleteObject(hmask)
        if hdc:
            user32.ReleaseDC(None, hdc)


class SystemTrayIcon:
    """
    Native Windows system tray icon (near the clock),
    running on a dedicated Win32 message-pump thread separate from Tkinter.
    """

    def __init__(self, cmd_queue):
        self.cmd_queue = cmd_queue
        self._lock = threading.Lock()
        self._state = {
            "status_key": "standby",
            "tooltip": "Pimax SLAM Frame v6 — Waiting for iRacing OpenXR…",
            "controls_visible": True,
            "display_mode": DISPLAY_MODE_OPENXR,
            "force_preview": False,
            "run_at_startup": False,
        }
        self._pending_balloon = None
        self._hwnd = None
        self._ready = threading.Event()
        self._thread = None
        self._wndproc_ref = None
        self._icons = {}
        self._taskbar_msg = 0
        self._last_toggle = 0.0
        self._class_name = f"PimaxSlamTrayWnd_{os.getpid()}"
        self._hinst = None
        self._stopped = False

    def start(self):
        if sys.platform != "win32":
            return
        self._thread = threading.Thread(target=self._run_loop, name="PimaxSlamTray", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=2.0)

    def update(self, status_key, tooltip, controls_visible, display_mode, force_preview, run_at_startup=False):
        if sys.platform != "win32":
            return
        with self._lock:
            self._state = {
                "status_key": status_key,
                "tooltip": str(tooltip)[:127],
                "controls_visible": bool(controls_visible),
                "display_mode": display_mode,
                "force_preview": bool(force_preview),
                "run_at_startup": bool(run_at_startup),
            }
        hwnd = self._hwnd
        if hwnd:
            user32.PostMessageW(hwnd, WM_TRAY_UPDATE, 0, 0)

    def show_balloon(self, title, text):
        if sys.platform != "win32":
            return
        with self._lock:
            self._pending_balloon = (str(title)[:63], str(text)[:255])
        hwnd = self._hwnd
        if hwnd:
            user32.PostMessageW(hwnd, WM_TRAY_BALLOON, 0, 0)

    def stop(self):
        if sys.platform != "win32" or self._stopped:
            return
        self._stopped = True
        hwnd = self._hwnd
        if hwnd:
            user32.PostMessageW(hwnd, WM_TRAY_STOP, 0, 0)
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None

    def _build_nid(self, flags):
        with self._lock:
            st = dict(self._state)
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 1
        nid.uFlags = flags
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = self._icons.get(st["status_key"]) or self._icons.get("standby")
        nid.szTip = st["tooltip"][:127]
        return nid

    def _add_icon(self):
        nid = self._build_nid(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

    def _modify_icon(self):
        nid = self._build_nid(NIF_ICON | NIF_TIP)
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _send_balloon(self):
        with self._lock:
            payload = self._pending_balloon
            self._pending_balloon = None
        if not payload:
            return
        title, text = payload
        nid = self._build_nid(NIF_INFO)
        nid.szInfoTitle = title
        nid.szInfo = text
        nid.dwInfoFlags = NIIF_INFO | NIIF_NOSOUND
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _delete_icon(self):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 1
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))

    def _show_context_menu(self, hwnd):
        with self._lock:
            st = dict(self._state)
        menu = user32.CreatePopupMenu()
        if not menu:
            return
        try:
            toggle_txt = (
                "Hide menu (Ctrl+Alt+H)"
                if st["controls_visible"]
                else "Show menu (Ctrl+Alt+H)"
            )
            user32.AppendMenuW(menu, MF_STRING, TRAY_CMD_TOGGLE, toggle_txt)
            user32.AppendMenuW(menu, MF_STRING | (MF_CHECKED if st["force_preview"] else 0), TRAY_CMD_PREVIEW, "Force frame preview")
            user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(
                menu,
                MF_STRING | (MF_CHECKED if st["display_mode"] == DISPLAY_MODE_ALWAYS else 0),
                TRAY_CMD_MODE_ALWAYS,
                DISPLAY_MODE_ALWAYS,
            )
            user32.AppendMenuW(
                menu,
                MF_STRING | (MF_CHECKED if st["display_mode"] == DISPLAY_MODE_OPENXR else 0),
                TRAY_CMD_MODE_OPENXR,
                DISPLAY_MODE_OPENXR,
            )
            user32.AppendMenuW(
                menu,
                MF_STRING | (MF_CHECKED if st["display_mode"] == DISPLAY_MODE_IRACING else 0),
                TRAY_CMD_MODE_IRACING,
                DISPLAY_MODE_IRACING,
            )
            user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(menu, MF_STRING, TRAY_CMD_CENTER_IRACING, "Center iRacing window")
            user32.AppendMenuW(
                menu,
                MF_STRING | (MF_CHECKED if st["run_at_startup"] else 0),
                TRAY_CMD_STARTUP,
                "Launch at Windows startup",
            )
            user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
            user32.AppendMenuW(menu, MF_STRING, TRAY_CMD_QUIT, "Quit Pimax SLAM Frame")

            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.SetForegroundWindow(hwnd)
            cmd = user32.TrackPopupMenu(
                menu, TPM_RETURNCMD | TPM_RIGHTBUTTON | TPM_BOTTOMALIGN,
                pt.x, pt.y, 0, hwnd, None,
            )
            user32.PostMessageW(hwnd, WM_NULL, 0, 0)
            if cmd:
                self.cmd_queue.put(int(cmd))
        finally:
            user32.DestroyMenu(menu)

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_TRAYICON:
            ev = lparam & 0xFFFF
            if ev == WM_LBUTTONUP:
                now = time.monotonic()
                if now - self._last_toggle > 0.35:
                    self._last_toggle = now
                    self.cmd_queue.put(TRAY_CMD_TOGGLE)
                return 0
            if ev == WM_LBUTTONDBLCLK:
                self._last_toggle = time.monotonic()
                self.cmd_queue.put(TRAY_CMD_TOGGLE)
                return 0
            if ev == WM_RBUTTONUP:
                self._show_context_menu(hwnd)
                return 0
            return 0
        if msg == WM_TRAY_UPDATE:
            self._modify_icon()
            return 0
        if msg == WM_TRAY_BALLOON:
            self._send_balloon()
            return 0
        if msg == WM_TRAY_STOP or msg == WM_CLOSE:
            self._delete_icon()
            user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        if self._taskbar_msg and msg == self._taskbar_msg:
            self._add_icon()
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _run_loop(self):
        try:
            self._hinst = kernel32.GetModuleHandleW(None)
            self._taskbar_msg = user32.RegisterWindowMessageW("TaskbarCreated")

            for key in STATUS_DOT_COLORS:
                self._icons[key] = create_hicon_for_status(32, key)

            self._wndproc_ref = WNDPROC(self._wndproc)
            wc = WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
            wc.lpfnWndProc = self._wndproc_ref
            wc.hInstance = self._hinst
            wc.lpszClassName = self._class_name
            user32.RegisterClassExW(ctypes.byref(wc))

            # Hidden WS_POPUP window (not HWND_MESSAGE) so TaskbarCreated is received after Explorer restarts
            hwnd = user32.CreateWindowExW(
                0, self._class_name, "PimaxSlamTrayHidden", WS_POPUP,
                0, 0, 0, 0, None, None, self._hinst, None,
            )
            self._hwnd = hwnd
            if hwnd:
                self._add_icon()
            self._ready.set()
            if not hwnd:
                return

            msg = MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        except Exception:
            self._ready.set()
        finally:
            if self._hwnd:
                try:
                    self._delete_icon()
                except Exception:
                    pass
                self._hwnd = None
            for hicon in self._icons.values():
                if hicon:
                    try:
                        user32.DestroyIcon(hicon)
                    except Exception:
                        pass
            self._icons.clear()
            if self._hinst:
                try:
                    user32.UnregisterClassW(self._class_name, self._hinst)
                except Exception:
                    pass


class PimaxSlamApp:
    DEFAULT_CONFIG = {
        "monitor_idx": 0,
        "hole_w": 1920,
        "hole_h": 1080,
        "offset_x": 0,
        "offset_y": 0,
        "pattern": "SLAM Pro (Lines + Markers)",
        "fg_pct": 76,
        "bg_pct": 5,
        "thickness": 4,
        "spacing": 110,
        "display_mode": DISPLAY_MODE_ALWAYS,
        "auto_write_ini": False,
        "renderer_ini_path": "",
        "show_menu_on_startup": True,
    }

    PRESETS = {
        "1280×720 (max markers)": (1280, 720),
        "1600×900": (1600, 900),
        "1920×1080 (recommended 4K)": (1920, 1080),
        "2560×1440": (2560, 1440),
    }

    def __init__(self):
        self.running = True
        self.redraw_job = None
        self.auto_ini_job = None
        self.hotkey_was_down = False
        self.controls_visible = True
        self.overlay_visible = False
        self.force_preview = False
        self._val_labels = {}
        self._last_xr_state = "absent"
        self._tray_queue = queue.Queue()
        self.tray = None
        self._win_icons = {}
        self._current_win_icon_key = None
        self._balloon_shown_once = False
        self._startup_status, self._startup_cmd = get_windows_startup_status()
        self.startup_enabled = (self._startup_status == "enabled")

        self.monitors = get_monitors()
        self.cfg = self.load_config()

        if self.cfg["monitor_idx"] >= len(self.monitors):
            self.cfg["monitor_idx"] = 0
        if self.cfg["display_mode"] not in DISPLAY_MODES:
            self.cfg["display_mode"] = DISPLAY_MODE_ALWAYS
        valid_patterns = [
            "SLAM Pro (Lines + Markers)",
            "High-contrast diagonal lines",
            "Checkerboard + Markers",
        ]
        if self.cfg.get("pattern") not in valid_patterns:
            self.cfg["pattern"] = valid_patterns[0]
        if not self.cfg["renderer_ini_path"]:
            self.cfg["renderer_ini_path"] = find_default_iracing_ini()

        # Main window = settings menu (Tk root), stays alive independently of OpenXR standby
        self.ctrl = tk.Tk()
        m0 = self.monitors[self.cfg["monitor_idx"]]
        self.dpi = get_system_dpi(self.ctrl)
        raw_scale = max(1.0, min(3.0, self.dpi / 96.0))
        # Cap scale so the whole settings window fits on screen even at 250–300% DPI
        max_height_scale = max(1.0, (m0["h"] * 0.90) / 890.0)
        self.scale = min(raw_scale, max_height_scale)
        try:
            self.ctrl.tk.call("tk", "scaling", (self.scale * 96.0) / 72.0)
        except Exception:
            pass

        self.ctrl.title("Pimax SLAM Frame v6 — Settings")
        self.ctrl.configure(bg="#1c1c1e")
        self.ctrl.resizable(True, True)
        self.ctrl.attributes("-topmost", True)
        self.ctrl.protocol("WM_DELETE_WINDOW", self.quit_app)

        # Secondary window = fullscreen click-through transparent overlay
        self.overlay = tk.Toplevel(self.ctrl)
        self.overlay.title("PimaxSLAMOverlay")
        self.overlay.overrideredirect(True)
        self.overlay.attributes("-topmost", True)
        if sys.platform == "win32":
            self.overlay.attributes("-transparentcolor", TRANS_COLOR)
        self.overlay.configure(bg=hex_gray(self.cfg["bg_pct"]))

        self.canvas = tk.Canvas(
            self.overlay,
            highlightthickness=0,
            bd=0,
            bg=hex_gray(self.cfg["bg_pct"]),
        )
        self.canvas.pack(fill="both", expand=True)

        self.build_controls()
        self.apply_monitor_geometry()
        self.overlay_visible = True
        self.redraw(allow_auto_ini=False)
        self.fit_control_window()

        # Start the system tray icon (near the clock) and assign window icons
        if sys.platform == "win32":
            self._init_window_icons()
            self.tray = SystemTrayIcon(self._tray_queue)
            self.tray.start()

        # Subtle notice if Windows startup points to another path/version or is disabled
        if self._startup_status == "other_version":
            self.status_label.configure(
                text="Windows startup points to another path/version: check the box to update to v6.",
                fg="#fbbf24",
            )
        elif self._startup_status == "disabled_by_taskmgr":
            self.status_label.configure(
                text="Windows startup is disabled in Task Manager: check the box to re-enable.",
                fg="#fbbf24",
            )

        # Apply Auto mode immediately on startup if configured
        self._evaluate_visibility(initial=True)

        # Show settings menu on startup by default (unless unchecked)
        if self.cfg.get("show_menu_on_startup", True):
            self.controls_visible = True
            self.ctrl.deiconify()
            self.ctrl.lift()
            self.ctrl.after(150, self._bring_menu_to_front)
        else:
            self.ctrl.withdraw()
            self.controls_visible = False

        if sys.platform == "win32":
            self._sync_tray_state()
            self.ctrl.after(120, self._poll_tray_commands)
            self.ctrl.after(200, self._poll_hotkey)
            self.ctrl.after(1200, self._poll_openxr)

    def _px(self, value):
        return max(1, int(round(value * self.scale)))

    # --- JSON Persistence ---
    def load_config(self):
        cfg = dict(self.DEFAULT_CONFIG)
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for k in cfg:
                    if k in data:
                        cfg[k] = data[k]
            except Exception:
                pass
        return cfg

    def save_config(self):
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self.cfg, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    # --- Compact Settings UI (4K / High DPI Ready) ---
    def build_controls(self):
        bg = "#1c1c1e"
        fg = "#eaeaea"
        muted = "#b0b0b8"
        btn_dark = "#2c2c2e"
        px = self._px

        style = ttk.Style(self.ctrl)
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=btn_dark,
            background="#3a3a3c",
            foreground=fg,
            arrowcolor=fg,
            bordercolor="#48484a",
            lightcolor=btn_dark,
            darkcolor=btn_dark,
            padding=(px(6), px(3)),
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", btn_dark), ("disabled", bg)],
            foreground=[("readonly", fg), ("disabled", muted)],
            selectbackground=[("readonly", btn_dark)],
            selectforeground=[("readonly", fg)],
            background=[("active", "#48484a"), ("readonly", "#3a3a3c")],
        )
        self.ctrl.option_add("*TCombobox*Listbox.background", btn_dark)
        self.ctrl.option_add("*TCombobox*Listbox.foreground", fg)
        self.ctrl.option_add("*TCombobox*Listbox.selectBackground", "#0a84ff")
        self.ctrl.option_add("*TCombobox*Listbox.selectForeground", "white")

        root = tk.Frame(self.ctrl, bg=bg)
        root.pack(fill="both", expand=True, padx=px(14), pady=px(10))
        root.columnconfigure(0, weight=1)

        row = 0
        tk.Label(
            root,
            text='SLAM Tracking Frame for Large Displays',
            bg=bg,
            fg=fg,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=row, column=0, sticky="ew")
        row += 1

        tk.Label(
            root,
            text="Transparent, click-through center cutout for iRacing.",
            bg=bg,
            fg=muted,
            justify="left",
            anchor="w",
            font=("Segoe UI", 8),
        ).grid(row=row, column=0, sticky="ew", pady=(px(1), px(4)))
        row += 1

        # Prominent hotkey reminder
        shortcut_banner = tk.Frame(
            root,
            bg="#1e293b",
            highlightbackground="#3b82f6",
            highlightthickness=1,
            padx=px(8),
            pady=px(4),
        )
        shortcut_banner.grid(row=row, column=0, sticky="ew", pady=(0, px(7)))
        shortcut_banner.columnconfigure(1, weight=1)
        tk.Label(
            shortcut_banner,
            text="Ctrl + Alt + H",
            bg="#0a84ff",
            fg="white",
            font=("Consolas", 9, "bold"),
            padx=px(6),
            pady=px(2),
        ).grid(row=0, column=0, sticky="w", padx=(0, px(8)))
        tk.Label(
            shortcut_banner,
            text="Show / hide this menu — active status icon in system tray (left/right click)",
            bg="#1e293b",
            fg="#e2e8f0",
            font=("Segoe UI", 8),
            anchor="w",
            justify="left",
        ).grid(row=0, column=1, sticky="w")
        row += 1

        # Target Display & SLAM Pattern side by side (saves vertical space on 4K)
        top_grid = tk.Frame(root, bg=bg)
        top_grid.grid(row=row, column=0, sticky="ew", pady=(0, px(8)))
        top_grid.columnconfigure(0, weight=1, uniform="top")
        top_grid.columnconfigure(1, weight=1, uniform="top")

        mon_col = tk.Frame(top_grid, bg=bg)
        mon_col.grid(row=0, column=0, sticky="ew", padx=(0, px(6)))
        mon_col.columnconfigure(0, weight=1)
        tk.Label(mon_col, text="Target display", bg=bg, fg=fg, font=("Segoe UI", 9, "bold"), anchor="w").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, px(2))
        )
        self.mon_var = tk.StringVar(value=self.monitors[self.cfg["monitor_idx"]]["label"])
        self.mon_combo = ttk.Combobox(
            mon_col,
            textvariable=self.mon_var,
            values=[m["label"] for m in self.monitors],
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 8),
        )
        self.mon_combo.grid(row=1, column=0, sticky="ew")
        self.mon_combo.bind("<<ComboboxSelected>>", self.on_monitor_change)
        tk.Button(
            mon_col,
            text="↻",
            bg=btn_dark,
            fg=fg,
            activebackground="#3a3a3c",
            activeforeground=fg,
            relief="flat",
            padx=px(8),
            pady=px(2),
            font=("Segoe UI", 9, "bold"),
            command=self.refresh_monitors,
        ).grid(row=1, column=1, padx=(px(4), 0), sticky="ns")

        pat_col = tk.Frame(top_grid, bg=bg)
        pat_col.grid(row=0, column=1, sticky="ew", padx=(px(6), 0))
        pat_col.columnconfigure(0, weight=1)
        tk.Label(pat_col, text="SLAM pattern", bg=bg, fg=fg, font=("Segoe UI", 9, "bold"), anchor="w").grid(
            row=0, column=0, sticky="w", pady=(0, px(2))
        )
        self.pat_var = tk.StringVar(value=self.cfg["pattern"])
        self.pat_combo = ttk.Combobox(
            pat_col,
            textvariable=self.pat_var,
            values=[
                "SLAM Pro (Lines + Markers)",
                "High-contrast diagonal lines",
                "Checkerboard + Markers",
            ],
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 8),
        )
        self.pat_combo.grid(row=1, column=0, sticky="ew")
        self.pat_combo.bind("<<ComboboxSelected>>", lambda e: self._update_cfg("pattern", self.pat_var.get()))
        row += 1

        # Automatic OpenXR display mode
        auto_box = tk.Frame(root, bg="#26262a", padx=px(8), pady=px(6))
        auto_box.grid(row=row, column=0, sticky="ew", pady=(0, px(8)))
        auto_box.columnconfigure(0, weight=1)

        auto_hdr = tk.Frame(auto_box, bg="#26262a")
        auto_hdr.grid(row=0, column=0, sticky="ew")
        auto_hdr.columnconfigure(0, weight=1)
        tk.Label(
            auto_hdr,
            text="Automatic display (OpenXR)",
            bg="#26262a",
            fg=fg,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        self.xr_badge = tk.Label(
            auto_hdr,
            text="● Always visible mode",
            bg="#26262a",
            fg="#93c5fd",
            font=("Segoe UI", 8),
            anchor="e",
        )
        self.xr_badge.grid(row=0, column=1, sticky="e")

        auto_row = tk.Frame(auto_box, bg="#26262a")
        auto_row.grid(row=1, column=0, sticky="ew", pady=(px(4), 0))
        auto_row.columnconfigure(0, weight=1)
        self.mode_var = tk.StringVar(value=self.cfg["display_mode"])
        self.mode_combo = ttk.Combobox(
            auto_row,
            textvariable=self.mode_var,
            values=DISPLAY_MODES,
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 8),
        )
        self.mode_combo.grid(row=0, column=0, sticky="ew", padx=(0, px(8)))
        self.mode_combo.bind("<<ComboboxSelected>>", self.on_display_mode_change)

        self.preview_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            auto_row,
            text="Force preview",
            variable=self.preview_var,
            command=self.on_preview_toggle,
            bg="#26262a",
            fg=fg,
            selectcolor="#1c1c1e",
            activebackground="#26262a",
            activeforeground=fg,
            font=("Segoe UI", 8),
            highlightthickness=0,
            bd=0,
        ).grid(row=0, column=1, sticky="e")

        auto_row2 = tk.Frame(auto_box, bg="#26262a")
        auto_row2.grid(row=2, column=0, sticky="ew", pady=(px(4), 0))
        auto_row2.columnconfigure(0, weight=1)
        auto_row2.columnconfigure(1, weight=1)

        self.show_menu_var = tk.BooleanVar(value=bool(self.cfg.get("show_menu_on_startup", True)))
        tk.Checkbutton(
            auto_row2,
            text="Show menu on startup",
            variable=self.show_menu_var,
            command=lambda: self._update_simple_cfg("show_menu_on_startup", bool(self.show_menu_var.get())),
            bg="#26262a",
            fg=fg,
            selectcolor="#1c1c1e",
            activebackground="#26262a",
            activeforeground=fg,
            font=("Segoe UI", 8),
            highlightthickness=0,
            bd=0,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self.startup_var = tk.BooleanVar(value=self.startup_enabled)
        tk.Checkbutton(
            auto_row2,
            text="Launch at Windows startup",
            variable=self.startup_var,
            command=self.on_startup_toggle,
            bg="#26262a",
            fg="#93c5fd",
            selectcolor="#1c1c1e",
            activebackground="#26262a",
            activeforeground="#bfdbfe",
            font=("Segoe UI", 8),
            highlightthickness=0,
            bd=0,
            anchor="e",
        ).grid(row=0, column=1, sticky="e")
        row += 1

        # Quick center cutout presets for iRacing
        tk.Label(
            root, text="Quick iRacing cutout size", bg=bg, fg=fg, font=("Segoe UI", 9, "bold"), anchor="w"
        ).grid(row=row, column=0, sticky="w", pady=(0, px(2)))
        row += 1
        preset_frame = tk.Frame(root, bg=bg)
        preset_frame.grid(row=row, column=0, sticky="ew", pady=(0, px(8)))
        preset_frame.columnconfigure(0, weight=1, uniform="preset")
        preset_frame.columnconfigure(1, weight=1, uniform="preset")
        for i, (label, (pw, ph)) in enumerate(self.PRESETS.items()):
            tk.Button(
                preset_frame,
                text=label,
                bg=btn_dark,
                fg=fg,
                activebackground="#3a3a3c",
                activeforeground=fg,
                relief="flat",
                font=("Segoe UI", 8),
                pady=px(4),
                command=lambda w=pw, h=ph: self.apply_preset(w, h),
            ).grid(row=i // 2, column=i % 2, sticky="ew", padx=px(2), pady=px(2))
        row += 1

        # Grille 2 colonnes de sliders
        m = self.monitors[self.cfg["monitor_idx"]]
        sliders_frame = tk.Frame(root, bg=bg)
        sliders_frame.grid(row=row, column=0, sticky="ew", pady=(0, px(6)))
        sliders_frame.columnconfigure(0, weight=1, uniform="sl")
        sliders_frame.columnconfigure(1, weight=1, uniform="sl")

        self.sl_w = self._make_slider(sliders_frame, 0, 0, "iRacing width (px)", 400, max(500, m["w"] - 80), self.cfg["hole_w"], "hole_w")
        self.sl_h = self._make_slider(sliders_frame, 0, 1, "iRacing height (px)", 300, max(400, m["h"] - 80), self.cfg["hole_h"], "hole_h")
        self.sl_ox = self._make_slider(sliders_frame, 1, 0, "X offset (px)", -m["w"] // 2, m["w"] // 2, self.cfg["offset_x"], "offset_x")
        self.sl_oy = self._make_slider(sliders_frame, 1, 1, "Y offset (px)", -m["h"] // 2, m["h"] // 2, self.cfg["offset_y"], "offset_y")
        self.sl_fg = self._make_slider(sliders_frame, 2, 0, "Pattern brightness (%)", 20, 100, self.cfg["fg_pct"], "fg_pct")
        self.sl_bg = self._make_slider(sliders_frame, 2, 1, "Dark background (%)", 0, 25, self.cfg["bg_pct"], "bg_pct")
        self.sl_th = self._make_slider(sliders_frame, 3, 0, "Line thickness (px)", 2, 12, self.cfg["thickness"], "thickness")
        self.sl_sp = self._make_slider(sliders_frame, 3, 1, "Pattern spacing (px)", 60, 240, self.cfg["spacing"], "spacing")
        row += 1

        # Exact coordinates readout
        self.info_label = tk.Label(
            root,
            text="iRacing area: --\nSLAM borders: --",
            bg="#262629",
            fg="#6ee7b7",
            font=("Consolas", 8),
            justify="left",
            anchor="w",
            padx=px(8),
            pady=px(5),
        )
        self.info_label.grid(row=row, column=0, sticky="ew", pady=(0, px(6)))
        row += 1

        # rendererDX11OpenXR.ini file controls
        ini_box = tk.Frame(root, bg="#26262a", padx=px(8), pady=px(5))
        ini_box.grid(row=row, column=0, sticky="ew", pady=(0, px(6)))
        ini_box.columnconfigure(0, weight=1)

        ini_hdr = tk.Frame(ini_box, bg="#26262a")
        ini_hdr.grid(row=0, column=0, sticky="ew")
        ini_hdr.columnconfigure(0, weight=1)
        tk.Label(
            ini_hdr,
            text="rendererDX11OpenXR.ini file",
            bg="#26262a",
            fg=fg,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self.auto_ini_var = tk.BooleanVar(value=bool(self.cfg.get("auto_write_ini", False)))
        tk.Checkbutton(
            ini_hdr,
            text="Auto-update (when iRacing is closed)",
            variable=self.auto_ini_var,
            command=self.on_auto_ini_toggle,
            bg="#26262a",
            fg="#93c5fd",
            selectcolor="#1c1c1e",
            activebackground="#26262a",
            activeforeground="#bfdbfe",
            font=("Segoe UI", 8),
            highlightthickness=0,
            bd=0,
        ).grid(row=0, column=1, sticky="e")

        ini_path_row = tk.Frame(ini_box, bg="#26262a")
        ini_path_row.grid(row=1, column=0, sticky="ew", pady=(px(3), 0))
        ini_path_row.columnconfigure(0, weight=1)
        self.ini_path_var = tk.StringVar(value=self.cfg.get("renderer_ini_path", ""))
        self.ini_entry = tk.Entry(
            ini_path_row,
            textvariable=self.ini_path_var,
            bg="#1c1c1e",
            fg="#d4d4d8",
            insertbackground=fg,
            relief="flat",
            font=("Consolas", 8),
        )
        self.ini_entry.grid(row=0, column=0, sticky="ew", ipady=px(3), padx=(0, px(5)))
        self.ini_entry.bind("<FocusOut>", lambda e: self._update_simple_cfg("renderer_ini_path", self.ini_path_var.get().strip()))
        tk.Button(
            ini_path_row,
            text="Browse…",
            bg="#3a3a3c",
            fg=fg,
            activebackground="#4a4a4d",
            activeforeground=fg,
            relief="flat",
            padx=px(8),
            pady=px(2),
            font=("Segoe UI", 8),
            command=self.browse_ini_file,
        ).grid(row=0, column=1, sticky="e")
        row += 1

        # Action buttons row 1: .ini
        btns1 = tk.Frame(root, bg=bg)
        btns1.grid(row=row, column=0, sticky="ew", pady=(0, px(4)))
        btns1.columnconfigure(0, weight=2)
        btns1.columnconfigure(1, weight=1)
        btns1.columnconfigure(2, weight=1)
        tk.Button(
            btns1,
            text="Apply to .ini",
            bg="#0a84ff",
            fg="white",
            activebackground="#0070e0",
            activeforeground="white",
            relief="flat",
            pady=px(5),
            font=("Segoe UI", 9, "bold"),
            command=self.apply_ini_clicked,
        ).grid(row=0, column=0, sticky="ew", padx=(0, px(3)))
        tk.Button(
            btns1,
            text="Copy .ini",
            bg="#3a3a3c",
            fg=fg,
            activebackground="#4a4a4d",
            activeforeground=fg,
            relief="flat",
            pady=px(5),
            font=("Segoe UI", 8),
            command=self.copy_ini_snippet,
        ).grid(row=0, column=1, sticky="ew", padx=px(3))
        tk.Button(
            btns1,
            text="Restore .bak",
            bg=btn_dark,
            fg=muted,
            activebackground="#3a3a3c",
            activeforeground=fg,
            relief="flat",
            pady=px(5),
            font=("Segoe UI", 8),
            command=self.restore_ini_backup,
        ).grid(row=0, column=2, sticky="ew", padx=(px(3), 0))
        row += 1

        # Action buttons row 2: window
        btns2 = tk.Frame(root, bg=bg)
        btns2.grid(row=row, column=0, sticky="ew", pady=(0, px(5)))
        btns2.columnconfigure(0, weight=2)
        btns2.columnconfigure(1, weight=2)
        btns2.columnconfigure(2, weight=1)
        tk.Button(
            btns2,
            text="Center iRacing window",
            bg="#2563eb",
            fg="white",
            activebackground="#1d4ed8",
            activeforeground="white",
            relief="flat",
            pady=px(4),
            font=("Segoe UI", 8, "bold"),
            command=self.center_iracing,
        ).grid(row=0, column=0, sticky="ew", padx=(0, px(3)))
        tk.Button(
            btns2,
            text="Hide (Ctrl+Alt+H)",
            bg=btn_dark,
            fg=fg,
            activebackground="#3a3a3c",
            activeforeground=fg,
            relief="flat",
            pady=px(4),
            font=("Segoe UI", 8),
            command=self.toggle_controls,
        ).grid(row=0, column=1, sticky="ew", padx=px(3))
        tk.Button(
            btns2,
            text="Quit",
            bg="#b91c1c",
            fg="white",
            activebackground="#991b1b",
            activeforeground="white",
            relief="flat",
            pady=px(4),
            font=("Segoe UI", 8, "bold"),
            command=self.quit_app,
        ).grid(row=0, column=2, sticky="ew", padx=(px(3), 0))
        row += 1

        tk.Label(
            root,
            text="OXRMC: Ctrl+Ins (Toggle)  •  Ctrl+Del (Calibrate)  •  Ctrl+Shift+Home (Lock COR)  •  Ctrl+Shift+S (Save)  •  Ctrl+D (Overlay)",
            bg="#26262a",
            fg="#cbd5e1",
            font=("Consolas", 7),
            anchor="w",
            justify="left",
            padx=px(6),
            pady=px(3),
            wraplength=px(560),
        ).grid(row=row, column=0, sticky="ew", pady=(0, px(4)))
        row += 1

        self.status_label = tk.Label(
            root,
            text="Ready. Launch iRacing in windowed or borderless mode.",
            bg=bg,
            fg=muted,
            font=("Segoe UI", 8),
            anchor="w",
            justify="left",
            wraplength=px(540),
        )
        self.status_label.grid(row=row, column=0, sticky="ew")

    def _make_slider(self, parent, grid_row, grid_col, label, min_v, max_v, init_v, cfg_key):
        px = self._px
        pad_l = 0 if grid_col == 0 else px(8)
        pad_r = px(8) if grid_col == 0 else 0

        cell = tk.Frame(parent, bg="#1c1c1e")
        cell.grid(row=grid_row, column=grid_col, sticky="ew", padx=(pad_l, pad_r), pady=(0, px(4)))
        cell.columnconfigure(0, weight=1)

        header = tk.Frame(cell, bg="#1c1c1e")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        tk.Label(
            header,
            text=label,
            bg="#1c1c1e",
            fg="#d4d4d8",
            font=("Segoe UI", 8),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        val_lbl = tk.Label(
            header,
            text=str(int(max(min_v, min(max_v, init_v)))),
            bg="#1c1c1e",
            fg="#eaeaea",
            font=("Consolas", 8, "bold"),
            anchor="e",
        )
        val_lbl.grid(row=0, column=1, sticky="e")
        self._val_labels[cfg_key] = val_lbl

        scale = tk.Scale(
            cell,
            from_=min_v,
            to=max_v,
            orient="horizontal",
            showvalue=False,
            bg="#1c1c1e",
            fg="#eaeaea",
            troughcolor="#3a3a3c",
            activebackground="#0a84ff",
            highlightthickness=0,
            bd=0,
            length=px(220),
            width=px(11),
            sliderlength=px(20),
            command=lambda val, k=cfg_key: self._on_slider_move(k, val),
        )
        scale.set(max(min_v, min(max_v, init_v)))
        scale.grid(row=1, column=0, sticky="ew", pady=(px(1), 0))
        return scale

    def _on_slider_move(self, key, val):
        iv = int(float(val))
        if key in self._val_labels:
            self._val_labels[key].configure(text=str(iv))
        self._update_cfg(key, iv)

    def _update_simple_cfg(self, key, val):
        self.cfg[key] = val
        self.save_config()

    def fit_control_window(self):
        self.ctrl.update_idletasks()
        m = self.monitors[self.cfg["monitor_idx"]]
        req_w = self.ctrl.winfo_reqwidth()
        req_h = self.ctrl.winfo_reqheight()
        max_w = int(m["w"] * 0.94)
        max_h = int(m["h"] * 0.92)
        win_w = min(req_w, max_w)
        win_h = min(req_h, max_h)
        pos_x = m["x"] + min(self._px(30), max(0, m["w"] - win_w))
        pos_y = m["y"] + min(self._px(30), max(0, m["h"] - win_h))
        self.ctrl.geometry(fmt_geom(win_w, win_h, pos_x, pos_y))
        self.ctrl.minsize(min(win_w, self._px(440)), min(win_h, self._px(420)))

    def _update_cfg(self, key, val):
        self.cfg[key] = val
        self.schedule_redraw()

    def apply_preset(self, pw, ph):
        m = self.monitors[self.cfg["monitor_idx"]]
        w = min(pw, max(400, m["w"] - 120))
        h = min(ph, max(300, m["h"] - 120))
        self.cfg["hole_w"] = w
        self.cfg["hole_h"] = h
        self.cfg["offset_x"] = 0
        self.cfg["offset_y"] = 0
        self.sl_w.set(w)
        self.sl_h.set(h)
        self.sl_ox.set(0)
        self.sl_oy.set(0)
        self.schedule_redraw()

    def refresh_monitors(self):
        self.monitors = get_monitors()
        self.mon_combo["values"] = [m["label"] for m in self.monitors]
        self.cfg["monitor_idx"] = 0
        self.mon_var.set(self.monitors[0]["label"])
        self._sync_slider_bounds()
        if self.overlay_visible:
            self.apply_monitor_geometry()
        self.redraw(allow_auto_ini=False)
        self.fit_control_window()

    def on_monitor_change(self, event=None):
        idx = self.mon_combo.current()
        if 0 <= idx < len(self.monitors):
            self.cfg["monitor_idx"] = idx
            self._sync_slider_bounds()
            if self.overlay_visible:
                self.apply_monitor_geometry()
            self.redraw(allow_auto_ini=False)
            self.fit_control_window()

    def _sync_slider_bounds(self):
        m = self.monitors[self.cfg["monitor_idx"]]
        self.sl_w.configure(to=max(500, m["w"] - 80))
        self.sl_h.configure(to=max(400, m["h"] - 80))
        self.sl_ox.configure(from_=-m["w"] // 2, to=m["w"] // 2)
        self.sl_oy.configure(from_=-m["h"] // 2, to=m["h"] // 2)

    def apply_monitor_geometry(self):
        m = self.monitors[self.cfg["monitor_idx"]]
        self.overlay.geometry(fmt_geom(m["w"], m["h"], m["x"], m["y"]))
        self.overlay.update_idletasks()
        if sys.platform == "win32":
            hwnd = get_hwnd(self.overlay)
            ex = _get_long(hwnd, GWL_EXSTYLE)
            ex |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
            _set_long(hwnd, GWL_EXSTYLE, ex)
            user32.SetWindowPos(
                hwnd,
                wintypes.HWND(HWND_TOPMOST),
                m["x"],
                m["y"],
                m["w"],
                m["h"],
                SWP_NOACTIVATE | SWP_FRAMECHANGED,
            )

    def show_overlay(self):
        if self.overlay_visible:
            return
        self.overlay.deiconify()
        self.apply_monitor_geometry()
        self.overlay_visible = True
        self.redraw(allow_auto_ini=False)
        if self.controls_visible:
            self.ctrl.lift()

    def hide_overlay(self):
        if not self.overlay_visible:
            return
        self.overlay.withdraw()
        self.overlay_visible = False

    def on_display_mode_change(self, event=None):
        self.cfg["display_mode"] = self.mode_var.get()
        self.save_config()
        self._evaluate_visibility(initial=False)

    def on_startup_toggle(self):
        desired = bool(self.startup_var.get())
        try:
            enabled, cmd = set_windows_startup(desired)
            self.startup_enabled = enabled
            self._startup_status = "enabled" if enabled else "disabled"
            self._startup_cmd = cmd
            if enabled:
                self.status_label.configure(
                    text="Windows startup enabled (pythonw.exe, no console window).",
                    fg="#6ee7b7",
                )
            else:
                self.status_label.configure(
                    text="Windows startup disabled.",
                    fg="#b0b0b8",
                )
        except Exception as exc:
            self._startup_status, self._startup_cmd = get_windows_startup_status()
            self.startup_enabled = (self._startup_status == "enabled")
            self.startup_var.set(self.startup_enabled)
            self.status_label.configure(
                text=f"Could not update Windows startup: {exc}",
                fg="#f87171",
            )
        self._sync_tray_state()

    def on_preview_toggle(self):
        self.force_preview = bool(self.preview_var.get())
        self._evaluate_visibility(initial=False)

    def _evaluate_visibility(self, initial=False):
        mode = self.cfg.get("display_mode", DISPLAY_MODE_ALWAYS)
        if self.force_preview:
            self.show_overlay()
            self.xr_badge.configure(text="● Forced preview", fg="#fbbf24")
            self._sync_tray_state()
            return

        if mode == DISPLAY_MODE_ALWAYS:
            self.show_overlay()
            self.xr_badge.configure(text="● Always visible", fg="#93c5fd")
            self._sync_tray_state()
            return

        state, detail = inspect_iracing_openxr_state()
        self._last_xr_state = state

        if mode == DISPLAY_MODE_OPENXR:
            should_show = state in ("openxr", "iracing_no_access")
        else:  # DISPLAY_MODE_IRACING
            should_show = state != "absent"

        if state == "openxr":
            self.xr_badge.configure(text=f"● {detail}", fg="#6ee7b7")
        elif state == "iracing_no_access":
            self.xr_badge.configure(text="● iRacing active (admin required for DLLs)", fg="#fbbf24")
        elif state == "non_openxr":
            color = "#6ee7b7" if should_show else "#fbbf24"
            self.xr_badge.configure(text=f"● {detail}", fg=color)
        else:
            self.xr_badge.configure(text="● Waiting for iRacing OpenXR…", fg="#9ca3af")

        if should_show:
            self.show_overlay()
        else:
            self.hide_overlay()
        self._sync_tray_state()

    def _poll_openxr(self):
        if not self.running:
            return
        try:
            mode = self.cfg.get("display_mode", DISPLAY_MODE_ALWAYS)
            if mode != DISPLAY_MODE_ALWAYS and not self.force_preview:
                self._evaluate_visibility(initial=False)
        except Exception:
            pass
        self.ctrl.after(1500, self._poll_openxr)

    def get_hole_rect(self):
        m = self.monitors[self.cfg["monitor_idx"]]
        mw, mh = m["w"], m["h"]
        hw = max(240, min(mw - 80, self.cfg["hole_w"]))
        hh = max(200, min(mh - 80, self.cfg["hole_h"]))
        hx = (mw - hw) // 2 + self.cfg["offset_x"]
        hy = (mh - hh) // 2 + self.cfg["offset_y"]
        hx = max(20, min(mw - hw - 20, hx))
        hy = max(20, min(mh - hh - 20, hy))
        return hx, hy, hw, hh

    def get_ini_updates(self):
        m = self.monitors[self.cfg["monitor_idx"]]
        hx, hy, hw, hh = self.get_hole_rect()
        tx = m["x"] + hx
        ty = m["y"] + hy
        return {
            "fullScreen": "0",
            "border": "0",
            "windowedMaximized": "0",
            "windowedAlignment": "0",
            "windowedWidth": str(hw),
            "windowedHeight": str(hh),
            "windowedXPos": str(tx),
            "windowedYPos": str(ty),
        }, (hx, hy, hw, hh, tx, ty)

    # --- High-Contrast SLAM Pattern Rendering ---
    def schedule_redraw(self):
        if self.redraw_job is not None:
            self.ctrl.after_cancel(self.redraw_job)
        self.redraw_job = self.ctrl.after(25, self.redraw)

    def redraw(self, allow_auto_ini=True):
        self.redraw_job = None
        m = self.monitors[self.cfg["monitor_idx"]]
        mw, mh = m["w"], m["h"]
        hx, hy, hw, hh = self.get_hole_rect()
        fg = hex_gray(self.cfg["fg_pct"])
        bg = hex_gray(self.cfg["bg_pct"])
        th = max(2, int(self.cfg["thickness"]))
        sp = max(60, int(self.cfg["spacing"]))
        pat = self.cfg["pattern"]

        c = self.canvas
        c.delete("all")
        c.configure(bg=bg)
        self.overlay.configure(bg=bg)

        c.create_rectangle(0, 0, mw, mh, fill=bg, outline="")

        if pat == "SLAM Pro (Lines + Markers)":
            self._draw_slam_pro(c, mw, mh, hx, hy, hw, hh, fg, bg, th, sp)
        elif pat == "High-contrast diagonal lines":
            self._draw_diagonals(c, mw, mh, hx, hy, hw, hh, fg, th, sp)
        else:
            self._draw_checkerboard_fiducials(c, mw, mh, hx, hy, hw, hh, fg, bg, th, sp)

        c.create_rectangle(2, 2, mw - 2, mh - 2, outline=fg, width=max(2, th))
        c.create_rectangle(hx - 4, hy - 4, hx + hw + 4, hy + hh + 4, outline=fg, width=4)
        self._draw_shortcut_label(c, mw, mh, hx, hy, hw, hh, fg, bg, th)
        c.create_rectangle(hx, hy, hx + hw, hy + hh, fill=TRANS_COLOR, outline="")

        abs_x = m["x"] + hx
        abs_y = m["y"] + hy
        self.info_label.configure(
            text=(
                f"iRacing area: {hw}×{hh}  |  Position: X={abs_x}  Y={abs_y}\n"
                f"SLAM borders: L={hx}px  R={mw-(hx+hw)}px  T={hy}px  B={mh-(hy+hh)}px"
            )
        )
        self.save_config()

        if allow_auto_ini and self.cfg.get("auto_write_ini", False):
            self._schedule_auto_ini_write()

    def _schedule_auto_ini_write(self):
        if self.auto_ini_job is not None:
            self.ctrl.after_cancel(self.auto_ini_job)
        self.auto_ini_job = self.ctrl.after(700, self._run_auto_ini_write)

    def _run_auto_ini_write(self):
        self.auto_ini_job = None
        if not self.cfg.get("auto_write_ini", False):
            return
        path = self.ini_path_var.get().strip()
        if not path or not os.path.isfile(path):
            return
        if find_iracing_sim_pids():
            self.status_label.configure(
                text="Auto-update deferred: close iRacing to write rendererDX11OpenXR.ini.",
                fg="#fbbf24",
            )
            return
        self._apply_ini_to_path(path, silent_if_unchanged=True)

    def _compute_shortcut_badge_layout(self, mw, hx, hy, hw, th):
        """Computes the pixel position and size of the Ctrl + Alt + H badge in the top border."""
        top_h = hy
        if top_h < 28:
            return None
        cx = hx + hw // 2
        fid_sz = max(44, min(220, int(top_h * 0.72))) if top_h >= 68 else 0
        fid_bot = ((top_h // 2) + (fid_sz // 2)) if fid_sz else 0
        y2_limit = hy - 8
        gap_below_fid = y2_limit - fid_bot - 6 if fid_sz else 0

        if fid_sz and gap_below_fid >= 28:
            # Enough clearance below the square fiducials: no overlap
            box_h = min(56, gap_below_fid)
            font_px = min(28, max(15, int(box_h * 0.56)))
            y2 = y2_limit
            y1 = y2 - box_h
        else:
            # Narrow top border: vertically centered above the iRacing cutout
            avail_h = max(20, top_h - 10)
            box_h = min(40, max(18, int(avail_h * 0.85)))
            font_px = min(20, max(11, int(box_h * 0.58)))
            y_mid = max(th + 2 + box_h // 2, (hy - 4) // 2)
            y1 = y_mid - box_h // 2
            y2 = y1 + box_h
            if y2 > hy - 6:
                y2 = hy - 6
                y1 = y2 - box_h
        if y1 < 3:
            y1 = 3
            y2 = min(hy - 6, y1 + box_h)
        if y2 - y1 < 16:
            return None
        label = "Menu : Ctrl + Alt + H"
        # Estimated width fallback if canvas bbox is unavailable
        pad_x = max(10, int(font_px * 0.7))
        pad_y = max(3, (y2 - y1 - font_px) // 2)
        return {
            "cx": cx,
            "cy": (y1 + y2) // 2,
            "y1": y1,
            "y2": y2,
            "font_px": font_px,
            "pad_x": pad_x,
            "pad_y": pad_y,
            "label": label,
            "border_w": max(2, min(4, th)),
        }

    def _draw_shortcut_label(self, c, mw, mh, hx, hy, hw, hh, fg, bg, th):
        """Draws the Ctrl + Alt + H shortcut badge inside the top SLAM frame border."""
        layout = self._compute_shortcut_badge_layout(mw, hx, hy, hw, th)
        if layout is None:
            return

        cx = layout["cx"]
        cy = layout["cy"]
        y1 = layout["y1"]
        y2 = layout["y2"]
        font_px = layout["font_px"]
        pad_x = layout["pad_x"]
        label = layout["label"]
        border_w = layout["border_w"]

        # Negative font size = exact pixels (independent of Windows DPI scaling)
        txt_id = c.create_text(
            cx,
            cy,
            text=label,
            fill=fg,
            font=("Segoe UI", -font_px, "bold"),
            anchor="center",
        )
        bbox = c.bbox(txt_id)
        if bbox:
            x1 = max(6, bbox[0] - pad_x)
            x2 = min(mw - 6, bbox[2] + pad_x)
            # Keep badge within horizontal bounds when very close to screen edges
            rect_y1 = min(y1, max(3, bbox[1] - 4))
            rect_y2 = max(y2, min(hy - 6, bbox[3] + 4))
        else:
            est_half = int(len(label) * font_px * 0.31) + pad_x
            x1 = max(6, cx - est_half)
            x2 = min(mw - 6, cx + est_half)
            rect_y1 = y1
            rect_y2 = y2

        if rect_y2 > hy - 6:
            rect_y2 = hy - 6

        bg_id = c.create_rectangle(
            x1, rect_y1, x2, rect_y2,
            fill=bg,
            outline=fg,
            width=border_w,
        )
        c.tag_raise(txt_id, bg_id)

    def _draw_fiducial(self, c, cx, cy, size, seed, fg, bg):
        if size < 36:
            return
        half = size // 2
        c.create_rectangle(cx - half, cy - half, cx + half, cy + half, fill=bg, outline="")
        b = int(size * 0.84) // 2
        c.create_rectangle(cx - b, cy - b, cx + b, cy + b, fill=fg, outline="")
        core_half = int(size * 0.64) // 2
        x0 = cx - core_half
        y0 = cy - core_half
        core_sz = core_half * 2
        c.create_rectangle(x0, y0, x0 + core_sz, y0 + core_sz, fill=bg, outline="")

        rng = random.Random(seed)
        bits = [[rng.randint(0, 1) for _ in range(4)] for _ in range(4)]
        bits[0][0] = 1
        bits[3][3] = 0
        bits[0][3] = 1
        bits[3][0] = 0
        cell = core_sz / 4.0
        for r in range(4):
            for col in range(4):
                if bits[r][col]:
                    cx1 = int(round(x0 + col * cell))
                    cy1 = int(round(y0 + r * cell))
                    cx2 = int(round(x0 + (col + 1) * cell))
                    cy2 = int(round(y0 + (r + 1) * cell))
                    c.create_rectangle(cx1, cy1, cx2, cy2, fill=fg, outline="")

    def _place_border_fiducials(self, c, mw, mh, hx, hy, hw, hh, fg, bg, start_seed=100):
        seed = start_seed
        top_h = hy
        bot_h = mh - (hy + hh)
        left_w = hx
        right_w = mw - (hx + hw)

        def row_markers(y_center, band_h, x_start, x_end):
            nonlocal seed
            if band_h < 68 or (x_end - x_start) < 80:
                return
            sz = max(44, min(220, int(band_h * 0.72)))
            usable = (x_end - x_start) - sz
            if usable < 0:
                return
            stride = max(sz + 30, int(sz * 1.65))
            count = max(1, int(usable // stride) + 1)
            if count == 1:
                xs = [(x_start + x_end) // 2]
            else:
                xs = [int(x_start + sz // 2 + i * (usable / (count - 1))) for i in range(count)]
            for x in xs:
                self._draw_fiducial(c, x, y_center, sz, seed, fg, bg)
                seed += 1

        def col_markers(x_center, band_w, y_start, y_end):
            nonlocal seed
            if band_w < 68 or (y_end - y_start) < 80:
                return
            sz = max(44, min(220, int(min(band_w * 0.72, (y_end - y_start) * 0.78))))
            usable = (y_end - y_start) - sz
            if usable < 0:
                return
            stride = max(sz + 30, int(sz * 1.65))
            count = max(1, int(usable // stride) + 1)
            if count == 1:
                ys = [(y_start + y_end) // 2]
            else:
                ys = [int(y_start + sz // 2 + i * (usable / (count - 1))) for i in range(count)]
            for y in ys:
                self._draw_fiducial(c, x_center, y, sz, seed, fg, bg)
                seed += 1

        row_markers(top_h // 2, top_h, 24, mw - 24)
        row_markers(hy + hh + bot_h // 2, bot_h, 24, mw - 24)
        col_markers(left_w // 2, left_w, hy + 16, hy + hh - 16)
        col_markers(hx + hw + right_w // 2, right_w, hy + 16, hy + hh - 16)

    def _draw_slam_pro(self, c, mw, mh, hx, hy, hw, hh, fg, bg, th, sp):
        cx = hx + hw // 2
        cy = hy + hh // 2
        left_w = hx
        right_w = mw - (hx + hw)
        top_h = hy
        bot_h = mh - (hy + hh)

        for i, x in enumerate(range(0, mw + 1, sp)):
            w_line = th if i % 2 == 0 else max(2, th // 2)
            c.create_line(x, 0, cx + (i % 3 - 1) * 80, cy, fill=fg, width=w_line)
        for i, x in enumerate(range(0, mw + 1, int(sp * 1.25))):
            w_line = th + 1 if i % 2 == 0 else max(2, th // 2)
            c.create_line(x, mh, cx - (i % 3 - 1) * 90, cy, fill=fg, width=w_line)
        for i, y in enumerate(range(0, mh + 1, sp)):
            w_line = th if i % 2 == 0 else max(2, th // 2)
            c.create_line(0, y, cx, cy + (i % 3 - 1) * 60, fill=fg, width=w_line)
        for i, y in enumerate(range(0, mh + 1, int(sp * 1.3))):
            w_line = th + 1 if i % 2 == 0 else max(2, th // 2)
            c.create_line(mw, y, cx, cy - (i % 3 - 1) * 70, fill=fg, width=w_line)

        for frac in (0.33, 0.66):
            rx1 = int(hx - left_w * frac)
            ry1 = int(hy - top_h * frac)
            rx2 = int(hx + hw + right_w * frac)
            ry2 = int(hy + hh + bot_h * frac)
            c.create_rectangle(rx1, ry1, rx2, ry2, outline=fg, width=max(2, th))

        tick = 18
        for x in range(hx, hx + hw, 55 if hx % 2 == 0 else 60):
            step_t = tick if x < cx else tick + 12
            c.create_line(x, hy - 6, x, hy - 6 - step_t, fill=fg, width=th)
            c.create_line(x, hy + hh + 6, x, hy + hh + 6 + (tick + 12 if x < cx else tick), fill=fg, width=th)
        for y in range(hy, hy + hh, 50):
            step_t = tick if y < cy else tick + 12
            c.create_line(hx - 6, y, hx - 6 - step_t, y, fill=fg, width=th)
            c.create_line(hx + hw + 6, y, hx + hw + 6 + (tick + 12 if y < cy else tick), y, fill=fg, width=th)

        self._place_border_fiducials(c, mw, mh, hx, hy, hw, hh, fg, bg, start_seed=2026)

    def _draw_diagonals(self, c, mw, mh, hx, hy, hw, hh, fg, th, sp):
        diag_span = mw + mh
        for i, offset in enumerate(range(-mh, diag_span, sp)):
            w_line = th + 2 if i % 2 == 0 else max(2, th // 2)
            c.create_line(offset, 0, offset + mh, mh, fill=fg, width=w_line)
        for i, offset in enumerate(range(-mh, diag_span, int(sp * 1.15))):
            w_line = th if i % 2 == 0 else max(2, th // 2)
            c.create_line(offset, mh, offset + mh, 0, fill=fg, width=w_line)

        arm = 16
        step_x = max(90, int(sp * 1.5))
        step_y = max(90, int(sp * 1.5))
        for y in range(step_y // 2, mh, step_y):
            for x in range(step_x // 2, mw, step_x):
                c.create_line(x - arm, y, x + arm, y, fill=fg, width=max(2, th))
                c.create_line(x, y - arm, x, y + arm, fill=fg, width=max(2, th))

    def _draw_checkerboard_fiducials(self, c, mw, mh, hx, hy, hw, hh, fg, bg, th, sp):
        tile = max(56, min(180, sp))
        rows = mh // tile + 2
        cols = mw // tile + 2
        for r in range(rows):
            for col in range(cols):
                if (r + col) % 2 == 0:
                    x1 = col * tile
                    y1 = r * tile
                    c.create_rectangle(x1, y1, x1 + tile, y1 + tile, fill=fg, outline="")
        self._place_border_fiducials(c, mw, mh, hx, hy, hw, hh, fg, bg, start_seed=4200)

    # --- rendererDX11OpenXR.ini Actions ---
    def browse_ini_file(self):
        cur = self.ini_path_var.get().strip()
        init_dir = os.path.dirname(cur) if cur and os.path.isdir(os.path.dirname(cur)) else os.path.expanduser("~")
        selected = filedialog.askopenfilename(
            parent=self.ctrl,
            title="Select rendererDX11OpenXR.ini",
            initialdir=init_dir,
            filetypes=[("iRacing INI files", "*.ini"), ("All files", "*.*")],
        )
        if selected:
            self.ini_path_var.set(selected)
            self.cfg["renderer_ini_path"] = selected
            self.save_config()
            self.status_label.configure(text=f"Selected file: {os.path.basename(selected)}", fg="#6ee7b7")

    def on_auto_ini_toggle(self):
        enabled = bool(self.auto_ini_var.get())
        self.cfg["auto_write_ini"] = enabled
        self.save_config()
        if enabled:
            self._schedule_auto_ini_write()
            self.status_label.configure(
                text="Auto-update enabled (writes when iRacing is closed).", fg="#93c5fd"
            )
        else:
            if self.auto_ini_job is not None:
                self.ctrl.after_cancel(self.auto_ini_job)
                self.auto_ini_job = None
            self.status_label.configure(text="Auto-update disabled.", fg="#b0b0b8")

    def apply_ini_clicked(self):
        path = self.ini_path_var.get().strip()
        if not path or not os.path.isfile(path):
            self.status_label.configure(
                text="rendererDX11OpenXR.ini not found — use Browse…", fg="#fbbf24"
            )
            return
        self.cfg["renderer_ini_path"] = path
        self.save_config()

        if find_iracing_sim_pids():
            proceed = messagebox.askyesno(
                "iRacing is running",
                "iRacing Simulator is currently running.\n"
                "When exiting, iRacing may overwrite edits made to rendererDX11OpenXR.ini.\n\n"
                "Update the file anyway?",
                parent=self.ctrl,
            )
            if not proceed:
                self.status_label.configure(text="Update canceled (close iRacing first).", fg="#fbbf24")
                return

        self._apply_ini_to_path(path, silent_if_unchanged=False)

    def _apply_ini_to_path(self, path, silent_if_unchanged=False):
        updates, (_, _, hw, hh, tx, ty) = self.get_ini_updates()
        try:
            changed, _bak = write_iracing_renderer_ini(path, updates)
            if changed:
                self.status_label.configure(
                    text=f"rendererDX11OpenXR.ini updated ({hw}×{hh} at X={tx}, Y={ty}). Backup: .orig.bak",
                    fg="#6ee7b7",
                )
            elif not silent_if_unchanged:
                self.status_label.configure(
                    text=f"rendererDX11OpenXR.ini is already up to date ({hw}×{hh} at X={tx}, Y={ty}).",
                    fg="#93c5fd",
                )
        except Exception as exc:
            self.status_label.configure(text=f"Error writing .ini: {exc}", fg="#f87171")

    def restore_ini_backup(self):
        path = self.ini_path_var.get().strip()
        bak_path = path + ".orig.bak" if path else ""
        if not bak_path or not os.path.isfile(bak_path):
            self.status_label.configure(text="No .orig.bak backup found for this file.", fg="#fbbf24")
            return
        if find_iracing_sim_pids():
            proceed = messagebox.askyesno(
                "iRacing is running",
                "Close iRacing before restoring the .ini file.\nRestore anyway?",
                parent=self.ctrl,
            )
            if not proceed:
                return
        try:
            shutil.copy2(bak_path, path)
            self.status_label.configure(text="rendererDX11OpenXR.ini restored from .orig.bak.", fg="#6ee7b7")
        except Exception as exc:
            self.status_label.configure(text=f"Restore error: {exc}", fg="#f87171")

    def copy_ini_snippet(self):
        updates, (_, _, hw, hh, tx, ty) = self.get_ini_updates()
        snippet = "\r\n".join(f"{k}={v}" for k, v in updates.items()) + "\r\n"

        copied = False
        if sys.platform == "win32":
            try:
                copied = copy_text_to_clipboard_win32(snippet, get_hwnd(self.ctrl))
            except Exception:
                copied = False

        if not copied:
            try:
                self.ctrl.clipboard_clear()
                self.ctrl.clipboard_append(snippet)
                self.ctrl.update()
                copied = True
            except Exception as exc:
                self.status_label.configure(text=f"Copy failed: {exc}", fg="#f87171")
                return

        if copied:
            self.status_label.configure(
                text=f"Copied to clipboard ({hw}×{hh}, X={tx}, Y={ty}) — ready to paste.",
                fg="#6ee7b7",
            )

    # --- iRacing Window Actions ---
    def center_iracing(self):
        if sys.platform != "win32":
            return
        m = self.monitors[self.cfg["monitor_idx"]]
        hx, hy, hw, hh = self.get_hole_rect()
        tx = m["x"] + hx
        ty = m["y"] + hy

        found = []

        def enum_cb(hwnd, lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            ln = user32.GetWindowTextLengthW(hwnd)
            if ln <= 0:
                return True
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW(hwnd, buf, ln + 1)
            if "iRacing.com Simulator" in buf.value:
                found.append(hwnd)
            return True

        cb = WNDENUMPROC(enum_cb)
        user32.EnumWindows(cb, 0)

        if not found:
            self.status_label.configure(text="iRacing not detected (start a session in windowed mode).", fg="#fbbf24")
            return

        hwnd = found[0]
        user32.ShowWindow(hwnd, SW_RESTORE)
        user32.SetWindowPos(hwnd, None, tx, ty, hw, hh, SWP_NOZORDER | SWP_NOACTIVATE)
        self.status_label.configure(text=f"iRacing centered ({hw}×{hh} at {tx}, {ty}).", fg="#6ee7b7")

    # --- Global Hotkey Ctrl + Alt + H ---
    def _poll_hotkey(self):
        if not self.running:
            return
        try:
            ctrl_down = bool(user32.GetAsyncKeyState(VK_CONTROL) & 0x8000)
            alt_down = bool(user32.GetAsyncKeyState(VK_MENU) & 0x8000)
            h_down = bool(user32.GetAsyncKeyState(VK_H) & 0x8000)
            combo = ctrl_down and alt_down and h_down
            if combo and not self.hotkey_was_down:
                self.toggle_controls()
            self.hotkey_was_down = combo
        except Exception:
            pass
        self.ctrl.after(150, self._poll_hotkey)

    def _init_window_icons(self):
        if sys.platform != "win32":
            return
        try:
            for key in STATUS_DOT_COLORS:
                self._win_icons[key] = (
                    create_hicon_for_status(16, key),
                    create_hicon_for_status(32, key),
                )
            self._apply_window_icon("standby")
        except Exception:
            pass

    def _apply_window_icon(self, status_key):
        if sys.platform != "win32" or status_key == self._current_win_icon_key:
            return
        pair = self._win_icons.get(status_key)
        if not pair:
            return
        small_h, big_h = pair
        try:
            hwnd = get_hwnd(self.ctrl)
            if small_h:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small_h)
            if big_h:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big_h)
            self._current_win_icon_key = status_key
        except Exception:
            pass

    def _sync_tray_state(self):
        mode = self.cfg.get("display_mode", DISPLAY_MODE_ALWAYS)
        status_key, tooltip = compute_tray_status(mode, self.force_preview, self._last_xr_state)
        self._apply_window_icon(status_key)
        if self.tray is not None:
            self.tray.update(
                status_key=status_key,
                tooltip=tooltip,
                controls_visible=self.controls_visible,
                display_mode=mode,
                force_preview=self.force_preview,
                run_at_startup=self.startup_enabled,
            )

    def _poll_tray_commands(self):
        if not self.running:
            return
        try:
            while True:
                cmd = self._tray_queue.get_nowait()
                if cmd == TRAY_CMD_TOGGLE:
                    self.toggle_controls()
                elif cmd == TRAY_CMD_PREVIEW:
                    self.force_preview = not self.force_preview
                    self.preview_var.set(self.force_preview)
                    self._evaluate_visibility(initial=False)
                elif cmd == TRAY_CMD_MODE_ALWAYS:
                    self.mode_var.set(DISPLAY_MODE_ALWAYS)
                    self.on_display_mode_change()
                elif cmd == TRAY_CMD_MODE_OPENXR:
                    self.mode_var.set(DISPLAY_MODE_OPENXR)
                    self.on_display_mode_change()
                elif cmd == TRAY_CMD_MODE_IRACING:
                    self.mode_var.set(DISPLAY_MODE_IRACING)
                    self.on_display_mode_change()
                elif cmd == TRAY_CMD_CENTER_IRACING:
                    self.center_iracing()
                elif cmd == TRAY_CMD_STARTUP:
                    self.startup_var.set(not self.startup_enabled)
                    self.on_startup_toggle()
                elif cmd == TRAY_CMD_QUIT:
                    self.quit_app()
                    return
        except queue.Empty:
            pass
        except Exception:
            pass
        self.ctrl.after(120, self._poll_tray_commands)

    def _bring_menu_to_front(self):
        if not self.running or not self.controls_visible:
            return
        try:
            self.ctrl.deiconify()
            self.ctrl.lift()
            self.ctrl.attributes("-topmost", True)
            self.ctrl.focus_force()
        except Exception:
            pass

    def toggle_controls(self):
        if self.controls_visible:
            self.ctrl.withdraw()
            self.controls_visible = False
            self._sync_tray_state()
            if self.tray is not None and not self._balloon_shown_once:
                self._balloon_shown_once = True
                _, tip = compute_tray_status(
                    self.cfg.get("display_mode", DISPLAY_MODE_ALWAYS),
                    self.force_preview,
                    self._last_xr_state,
                )
                self.tray.show_balloon(
                    "Pimax SLAM Frame is active",
                    f"{tip}\nLeft-click here or press Ctrl + Alt + H to reopen the menu.",
                )
        else:
            self.ctrl.deiconify()
            self.ctrl.lift()
            self.ctrl.attributes("-topmost", True)
            self.ctrl.focus_force()
            self.controls_visible = True
            self._sync_tray_state()

    def quit_app(self):
        if not self.running:
            return
        self.running = False
        self.save_config()
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
            self.tray = None
        try:
            self.ctrl.destroy()
        except Exception:
            pass
        if sys.platform == "win32":
            for pair in self._win_icons.values():
                for hicon in pair:
                    if hicon:
                        try:
                            user32.DestroyIcon(hicon)
                        except Exception:
                            pass
            self._win_icons.clear()

    def run(self):
        self.ctrl.mainloop()


if __name__ == "__main__":
    try:
        app = PimaxSlamApp()
        app.run()
    except Exception:
        tb = traceback.format_exc()
        log_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "pimax_slam_error.log"
        )
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(tb)
        except Exception:
            pass
        try:
            err_root = tk.Tk()
            err_root.withdraw()
            messagebox.showerror(
                "Pimax SLAM Frame Error",
                f"An unexpected error occurred (log saved to pimax_slam_error.log):\n\n{tb[-600:]}",
            )
            err_root.destroy()
        except Exception:
            pass
