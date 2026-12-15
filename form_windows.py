"""An isolated Win32 form for the MCP client test."""
import os

import win32api
import win32con as wc
import win32gui as gui


def command(hwnd, message, wparam, lparam):
    if win32api.LOWORD(wparam) == 101:
        gui.SetWindowText(status, gui.GetWindowText(entry))
    return 0


def destroy(*args):
    gui.PostQuitMessage(0)
    return 0


instance = win32api.GetModuleHandle(None)
cls = gui.WNDCLASS()
cls.hInstance = instance
cls.lpszClassName = "McpTestWindow"
cls.lpfnWndProc = {wc.WM_COMMAND: command, wc.WM_DESTROY: destroy}
cls.hbrBackground = wc.COLOR_WINDOW + 1
gui.RegisterClass(cls)
window = gui.CreateWindow(cls.lpszClassName, os.environ.get("LAB_TITLE", "AT-SPI Lab"),
                          wc.WS_OVERLAPPEDWINDOW, 80, 80, 390, 255, 0, 0, instance, None)


def child(kind, text, y, identifier, style=0):
    return gui.CreateWindow(kind, text, wc.WS_CHILD | wc.WS_VISIBLE | style,
                            16, y, 335, 26, window, identifier, instance, None)


child("STATIC", "Message", 8, 99)
entry = child("EDIT", "", 36, 100, wc.WS_BORDER | wc.WS_TABSTOP)
child("BUTTON", "Apply", 72, 101, wc.WS_TABSTOP)
status = child("STATIC", "Waiting", 110, 102)
child("EDIT", "demo-secret", 146, 103, wc.ES_PASSWORD | wc.WS_BORDER)
gui.ShowWindow(window, wc.SW_SHOW)
gui.PumpMessages()
