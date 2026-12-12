# -*- coding: utf-8 -*-
"""core.win32_tray: Pure-ctypes native Win32 Shell_NotifyIconW system tray backend."""

import ctypes
import ctypes.wintypes as wt
from dataclasses import dataclass
import logging
from pathlib import Path
import sys
import threading
from typing import Any, Callable, Optional, Sequence

try:
    from core.paths import APP_DIR, WORKSPACE_DIR
except ImportError:
    WORKSPACE_DIR = Path(__file__).resolve().parent.parent
    APP_DIR = WORKSPACE_DIR

logger_instance = logging.getLogger("SmartShutdown")
WM_NULL, WM_DESTROY, WM_CLOSE, WM_COMMAND, WM_CONTEXTMENU = 0x0000, 0x0002, 0x0010, 0x0111, 0x007B
WM_TRAYICON, WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0401, 0x0202, 0x0203, 0x0205
NIM_ADD, NIM_MODIFY, NIM_DELETE = 0x0, 0x1, 0x2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
NIIF_INFO, NIIF_NOSOUND = 0x1, 0x10
MF_STRING, MF_SEPARATOR = 0x0000, 0x0800
TPM_LEFTALIGN, TPM_RIGHTBUTTON, TPM_NONOTIFY, TPM_RETURNCMD = 0x0000, 0x0002, 0x0080, 0x0100
IMAGE_ICON, LR_LOADFROMFILE, IDI_APPLICATION, CS_HV, HWND_MESSAGE = 1, 0x0010, 32512, 0x0003, -3
LRESULT = ctypes.c_ssize_t
WNDPROC = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class GUID(ctypes.Structure):
    """Win32 GUID structure for NOTIFYICONDATAW alignment."""
    _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD), ("Data4", ctypes.c_ubyte * 8)]


class WNDCLASSEXW(ctypes.Structure):
    """Win32 WNDCLASSEXW window class descriptor."""
    _fields_ = [
        ("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON), ("hCursor", wt.HANDLE),
        ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    """Win32 NOTIFYICONDATAW V4 notification area structure (64-bit safe)."""
    _fields_ = [
        ("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT),
        ("uCallbackMessage", wt.UINT), ("hIcon", wt.HICON), ("szTip", wt.WCHAR * 128),
        ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256),
        ("uVersion", wt.UINT), ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD),
        ("guidItem", GUID), ("hBalloonIcon", wt.HICON),
    ]


@dataclass(frozen=True)
class TrayMenuItem:
    """Menu entry definition for Win32TrayIcon."""
    item_id: int
    label: str
    callback: Optional[Callable[[], None]] = None
    is_default: bool = False


def resolve_tray_icon_path() -> Optional[Path]:
    """Locate bundled smart_shutdown.ico asset if present on disk."""
    for base in (APP_DIR, WORKSPACE_DIR):
        p = Path(base) / "assets" / "smart_shutdown.ico"
        if p.is_file():
            return p
    return None


def _get_win32_libs() -> tuple[Any, Any, Any]:
    return ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32


def _configure_win32_api(u32: Any, sh32: Any, k32: Any) -> None:
    """Bind 64-bit safe argtypes and restypes on Win32 tray API functions."""
    ci, cw, hp, d, u, h = ctypes.c_int, wt.LPCWSTR, ctypes.POINTER, wt.DWORD, wt.UINT, wt.HWND
    specs = (
        (k32, "GetModuleHandleW", [cw], wt.HMODULE), (u32, "RegisterWindowMessageW", [cw], u),
        (u32, "RegisterClassExW", [hp(WNDCLASSEXW)], wt.ATOM), (u32, "UnregisterClassW", [cw, wt.HINSTANCE], wt.BOOL),
        (u32, "CreateWindowExW", [d, cw, cw, d, ci, ci, ci, ci, h, wt.HMENU, wt.HINSTANCE, wt.LPVOID], h),
        (u32, "DestroyWindow", [h], wt.BOOL), (u32, "DefWindowProcW", [h, u, wt.WPARAM, wt.LPARAM], LRESULT),
        (u32, "GetMessageW", [hp(wt.MSG), h, u, u], ci), (u32, "TranslateMessage", [hp(wt.MSG)], wt.BOOL),
        (u32, "DispatchMessageW", [hp(wt.MSG)], LRESULT), (u32, "PostMessageW", [h, u, wt.WPARAM, wt.LPARAM], wt.BOOL),
        (u32, "PostQuitMessage", [ci], None), (u32, "CreatePopupMenu", [], wt.HMENU),
        (u32, "AppendMenuW", [wt.HMENU, u, ctypes.c_size_t, cw], wt.BOOL),
        (u32, "TrackPopupMenu", [wt.HMENU, u, ci, ci, ci, h, wt.LPVOID], ci),
        (u32, "DestroyMenu", [wt.HMENU], wt.BOOL), (u32, "SetForegroundWindow", [h], wt.BOOL),
        (u32, "GetCursorPos", [hp(wt.POINT)], wt.BOOL), (u32, "LoadImageW", [wt.HINSTANCE, cw, u, ci, ci, u], wt.HANDLE),
        (u32, "LoadIconW", [wt.HINSTANCE, cw], wt.HICON), (u32, "DestroyIcon", [wt.HICON], wt.BOOL),
        (sh32, "Shell_NotifyIconW", [d, hp(NOTIFYICONDATAW)], wt.BOOL),
    )
    for lib, name, argtypes, restype in specs:
        fn = getattr(lib, name, None)
        if fn is not None: fn.argtypes, fn.restype = argtypes, restype


class Win32TrayIcon:
    """Native Win32 Shell_NotifyIconW tray icon with duck-typed pystray lifecycle API."""

    def __init__(self, name: str, title: str, menu_items: Sequence[TrayMenuItem], on_activate: Optional[Callable[[], None]] = None) -> None:
        self.name, self.title, self.menu_items, self.on_activate = name, title, list(menu_items), on_activate
        self.icon_path: Optional[Path] = resolve_tray_icon_path()
        self._callbacks = {m.item_id: m.callback for m in self.menu_items if m.callback is not None}
        self._default_cb = next((m.callback for m in self.menu_items if m.is_default and m.callback), None)
        self._hwnd, self._hicon, self._owns_hicon, self._class_atom, self._hinst = None, None, False, 0, None
        self._class_name, self._nid, self._wndproc_ref, self._tb_msg = f"SmartShutdownTray_{id(self)}", None, None, 0
        self._thread: Optional[threading.Thread] = None
        self._ready, self._started, self._stopped = threading.Event(), False, False
        self._cleanup_lock = threading.Lock()

    @property
    def is_running(self) -> bool:
        """Return True while the native tray icon is registered and not stopped."""
        return bool(self._started and not self._stopped)

    def _load_hicon(self, u32: Any) -> Optional[int]:
        if self.icon_path and Path(self.icon_path).is_file():
            hi = u32.LoadImageW(None, str(self.icon_path), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            if hi: self._owns_hicon = True; return hi
        self._owns_hicon = False
        return u32.LoadIconW(None, ctypes.cast(ctypes.c_void_p(IDI_APPLICATION), wt.LPCWSTR))

    def _release_hicon(self, u32: Any) -> None:
        if self._hicon and self._owns_hicon:
            try: u32.DestroyIcon(self._hicon)
            except Exception: pass
        self._hicon, self._owns_hicon = None, False

    def _add_tray_icon(self, sh32: Any) -> bool:
        if not self._hwnd: return False
        self._nid = NOTIFYICONDATAW(cbSize=ctypes.sizeof(NOTIFYICONDATAW), hWnd=self._hwnd, uID=1, uFlags=NIF_MESSAGE | NIF_ICON | NIF_TIP, uCallbackMessage=WM_TRAYICON, hIcon=self._hicon or 0, szTip=self.title[:127])
        return bool(sh32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self._nid)))

    def notify(self, message: str, title: Optional[str] = None) -> bool:
        """Show an opt-in Win32 balloon notification via NIM_MODIFY and NIF_INFO."""
        if not self._hwnd or self._stopped: return False
        _, sh32, _ = _get_win32_libs()
        nid = NOTIFYICONDATAW(
            cbSize=ctypes.sizeof(NOTIFYICONDATAW), hWnd=self._hwnd, uID=1, uFlags=NIF_INFO,
            szInfo=str(message or "")[:255], szInfoTitle=str(title or self.title or "Smart Shutdown")[:63],
            dwInfoFlags=NIIF_INFO | NIIF_NOSOUND,
        )
        try: return bool(sh32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid)))
        except Exception: return False

    def _delete_tray_icon(self, sh32: Any) -> None:
        if self._nid is not None:
            try: sh32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._nid))
            except Exception: pass
            self._nid = None

    def _run_callback(self, cb: Optional[Callable[[], None]]) -> None:
        if callable(cb):
            try: cb()
            except Exception as exc: logger_instance.error(f"[WIN32_TRAY] Menu callback error: {exc}")

    def _show_context_menu(self, hwnd: int, u32: Any) -> None:
        hmenu = u32.CreatePopupMenu()
        if not hmenu: return
        try:
            for item in self.menu_items:
                sep = item.label in ("-", "---")
                u32.AppendMenuW(hmenu, MF_SEPARATOR if sep else MF_STRING, 0 if sep else item.item_id, None if sep else item.label)
            pt = wt.POINT(); u32.GetCursorPos(ctypes.byref(pt)); u32.SetForegroundWindow(hwnd)
            cmd = u32.TrackPopupMenu(hmenu, TPM_LEFTALIGN | TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY, pt.x, pt.y, 0, hwnd, None)
            u32.PostMessageW(hwnd, WM_NULL, 0, 0)
            if cmd: self._run_callback(self._callbacks.get(int(cmd)))
        finally:
            u32.DestroyMenu(hmenu)

    def _window_proc(self, hwnd: int, msg: int, wparam: int, lparam: int) -> int:
        u32, sh32, _ = _get_win32_libs()
        if self._tb_msg and msg == self._tb_msg: self._add_tray_icon(sh32); return 0
        if msg == WM_TRAYICON:
            evt = int(lparam) & 0xFFFF
            if evt == WM_LBUTTONUP: self._run_callback(self.on_activate or self._default_cb)
            elif evt in (WM_RBUTTONUP, WM_CONTEXTMENU): self._show_context_menu(hwnd, u32)
            return 0
        if msg == WM_COMMAND: self._run_callback(self._callbacks.get(int(wparam) & 0xFFFF)); return 0
        if msg == WM_CLOSE: self._cleanup_res(u32, sh32); return 0
        if msg == WM_DESTROY: self._delete_tray_icon(sh32); self._release_hicon(u32); u32.PostQuitMessage(0); return 0
        return u32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _cleanup_res(self, u32: Any, sh32: Any) -> None:
        with self._cleanup_lock:
            self._delete_tray_icon(sh32)
            if self._hwnd:
                hwnd, self._hwnd = self._hwnd, None
                try: u32.DestroyWindow(hwnd)
                except Exception: pass
            self._release_hicon(u32)
            if self._class_atom:
                self._class_atom = 0
                try: u32.UnregisterClassW(self._class_name, self._hinst)
                except Exception: pass

    def run(self) -> bool:
        """Create hidden Win32 window, register tray icon, and pump messages."""
        u32, sh32, k32 = _get_win32_libs()
        _configure_win32_api(u32, sh32, k32)
        self._hinst = k32.GetModuleHandleW(None)
        self._tb_msg = int(u32.RegisterWindowMessageW("TaskbarCreated") or 0)
        self._hicon, self._wndproc_ref = self._load_hicon(u32), WNDPROC(self._window_proc)
        wc = WNDCLASSEXW(cbSize=ctypes.sizeof(WNDCLASSEXW), style=CS_HV, lpfnWndProc=self._wndproc_ref, hInstance=self._hinst, hIcon=self._hicon or 0, hIconSm=self._hicon or 0, lpszClassName=self._class_name)
        self._class_atom = int(u32.RegisterClassExW(ctypes.byref(wc)) or 0)
        self._hwnd = u32.CreateWindowExW(0, self._class_name, self.title, 0, 0, 0, 0, 0, wt.HWND(HWND_MESSAGE), None, self._hinst, None)
        if not self._hwnd or not self._add_tray_icon(sh32):
            self._cleanup_res(u32, sh32); self._started = False; self._ready.set(); return False
        self._started = True; self._ready.set()
        msg = wt.MSG()
        while not self._stopped and u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.TranslateMessage(ctypes.byref(msg)); u32.DispatchMessageW(ctypes.byref(msg))
        self._cleanup_res(u32, sh32); self._started = False; return True

    def run_detached(self) -> bool:
        """Start the Win32 tray loop on a background daemon thread."""
        if self._started or self._stopped: return self.is_running
        self._ready.clear()
        self._thread = threading.Thread(target=self.run, daemon=True, name="Win32TrayWorkerThread")
        self._thread.start(); self._ready.wait(timeout=2.0)
        return self.is_running

    def stop(self) -> bool:
        """Remove tray icon, close hidden window, and join worker thread."""
        if self._stopped and not self._started:
            return False
        self._stopped, self._started = True, False
        u32, sh32, _ = _get_win32_libs()
        hwnd = self._hwnd
        if hwnd:
            try:
                u32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            except Exception:
                pass
        if self._thread and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=1.5)
        if self._thread is None or not self._thread.is_alive() or threading.current_thread() is self._thread:
            self._cleanup_res(u32, sh32)
        self._ready.set()
        return True


def create_win32_tray_icon(app_reference: Any, menu_items: Sequence[TrayMenuItem], on_activate: Optional[Callable[[], None]] = None, icon_path: Optional[Path] = None) -> Optional[Win32TrayIcon]:
    """Construct a native Win32TrayIcon on Windows, returning None on other platforms."""
    if sys.platform != "win32": return None
    icon = Win32TrayIcon("SmartShutdown", "Smart Shutdown Cockpit", menu_items, on_activate=on_activate)
    if icon_path is not None: icon.icon_path = icon_path
    return icon


__all__ = ["TrayMenuItem", "Win32TrayIcon", "create_win32_tray_icon", "resolve_tray_icon_path"]
