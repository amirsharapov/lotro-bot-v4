"""Window-specific messages only. Never inject system-wide mouse or keyboard input."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import PureWindowsPath
import time

from src.constants import LOTRO_WINDOW_NAME


class SafetyStop(RuntimeError):
    pass


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = result
    return fn


user = c.WinDLL('user32', use_last_error=True)
kernel = c.WinDLL('kernel32', use_last_error=True)
foreground = bind(user, 'GetForegroundWindow', w.HWND)
visible = bind(user, 'IsWindowVisible', w.BOOL, w.HWND)
iconic = bind(user, 'IsIconic', w.BOOL, w.HWND)
enabled = bind(user, 'IsWindowEnabled', w.BOOL, w.HWND)
title = bind(user, 'GetWindowTextW', c.c_int, w.HWND, w.LPWSTR, c.c_int)
owner = bind(user, 'GetWindowThreadProcessId', w.DWORD, w.HWND, c.POINTER(w.DWORD))
open_process = bind(kernel, 'OpenProcess', w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
image_name = bind(kernel, 'QueryFullProcessImageNameW', w.BOOL, w.HANDLE,
                  w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
close = bind(kernel, 'CloseHandle', w.BOOL, w.HANDLE)
cursor = bind(user, 'GetCursorPos', w.BOOL, c.POINTER(w.POINT))
at_point = bind(user, 'WindowFromPoint', w.HWND, w.POINT)
to_client = bind(user, 'ScreenToClient', w.BOOL, w.HWND, c.POINTER(w.POINT))
client_rect = bind(user, 'GetClientRect', w.BOOL, w.HWND, c.POINTER(w.RECT))
window_rect = bind(user, 'GetWindowRect', w.BOOL, w.HWND, c.POINTER(w.RECT))
post = bind(user, 'PostMessageW', w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
scan = bind(user, 'MapVirtualKeyW', w.UINT, w.UINT, w.UINT)
key_state = bind(user, 'GetAsyncKeyState', c.c_short, c.c_int)


def checked(ok):
    if not ok:
        raise SafetyStop('Windows could not verify or deliver the requested action.')


def position():
    p = w.POINT()
    checked(cursor(c.byref(p)))
    return p.x, p.y


def identity(hwnd):
    checked(hwnd)
    pid = w.DWORD()
    thread = owner(hwnd, c.byref(pid))
    checked(thread and pid.value)
    buf = c.create_unicode_buffer(512)
    checked(title(hwnd, buf, len(buf)))
    if buf.value != LOTRO_WINDOW_NAME:
        raise SafetyStop('Expected the LOTRO window title.')
    return thread, pid.value


def executable(pid):
    handle = open_process(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    checked(handle)
    try:
        buf = c.create_unicode_buffer(32768)
        size = w.DWORD(len(buf))
        checked(image_name(handle, 0, buf, c.byref(size)))
        return PureWindowsPath(buf.value).name.lower()
    finally:
        close(handle)


def bounds(hwnd):
    r = w.RECT()
    checked(window_rect(hwnd, c.byref(r)))
    return r.left, r.top, r.right, r.bottom


KEYS = {'shift': 16, 'ctrl': 17, 'alt': 18, 'esc': 27, 'space': 32}
KEYS.update({k: ord(k.upper()) for k in 'abcdefghijklmnopqrstuvwxyz'})


class Target:
    def __init__(self):
        self.hwnd = foreground()
        self.owner = identity(self.hwnd)
        if executable(self.owner[1]) not in ('lotroclient.exe', 'lotroclient64.exe'):
            raise SafetyStop('Unexpected foreground executable.')
        self.bounds = bounds(self.hwnd)
        self.stopped = False
        self.held = {}
        self.check()

    def check(self):
        if self.stopped:
            raise SafetyStop('Session stopped.')
        self.stopped = True
        h = self.hwnd
        if (key_state(0x7B) & 0x8000 or foreground() != h or not visible(h)
                or iconic(h) or not enabled(h) or identity(h) != self.owner
                or bounds(h) != self.bounds):
            raise SafetyStop('F12 pressed or LOTRO focus, identity or position changed.')
        self.stopped = False

    def wait(self, seconds):
        end = time.monotonic() + seconds
        while True:
            self.check()
            remaining = end - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(remaining, 0.05))

    def point(self, x, y):
        self.check()
        p = w.POINT(x, y)
        r = w.RECT()
        checked(at_point(p) == self.hwnd)
        checked(to_client(self.hwnd, c.byref(p)))
        checked(client_rect(self.hwnd, c.byref(r)))
        checked(0 <= p.x < min(r.right, 32768) and 0 <= p.y < min(r.bottom, 32768))
        return p.x | (p.y << 16)

    def send(self, msg, param, data):
        self.check()
        checked(post(self.hwnd, msg, param, data))

    def click(self, x, y):
        xy = self.point(x, y)
        self.send(0x200, 0, xy)  # WM_MOUSEMOVE
        self.send(0x201, 1, xy)  # WM_LBUTTONDOWN
        self.send(0x202, 0, xy)  # WM_LBUTTONUP

    def down(self, key):
        vk = KEYS[key]
        data = 1 | (scan(vk, 0) << 16)
        if 'alt' in self.held:
            data |= 1 << 29
        msg = 0x104 if ('alt' in self.held or key == 'alt') and 'ctrl' not in self.held else 0x100
        self.send(msg, vk, data)
        self.held[key] = (msg + 1, vk, data | 0xC0000000)

    def up(self, key):
        self.send(*self.held[key])
        del self.held[key]


_target = None


def start():
    global _target
    print('Focus LOTRO within 5 seconds. Hold F12 to stop.')
    time.sleep(5)
    _target = Target()


def target():
    if _target is None:
        raise SafetyStop('No verified game window.')
    return _target


def sleep(seconds):
    target().wait(seconds)
