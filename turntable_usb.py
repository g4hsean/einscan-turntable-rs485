#!/usr/bin/env python3
"""Drive the turntable through a powered EinScan-SP scanner head's USB port (Windows only).

    python turntable_usb.py version | status | stop | zero
    python turntable_usb.py move 90 --wait

Uses the same 16-byte packets as turntable_rs485.py. Useful for comparing the two links.
"""
import argparse
import ctypes as C
import ctypes.wintypes as W
import subprocess
import sys

import turntable_rs485 as tt

HID_INTERFACE = "{4d1e55b2-f16f-11cf-88cb-001111000030}"
FIND = ("(Get-PnpDevice -PresentOnly -Class HIDClass | Where-Object InstanceId "
        "-match '^HID.VID_0483&PID_5750&MI_02').InstanceId")


class Overlapped(C.Structure):
    _fields_ = [("Internal", C.c_void_p), ("InternalHigh", C.c_void_p), ("Offset", W.DWORD),
                ("OffsetHigh", W.DWORD), ("hEvent", W.HANDLE)]


def load():
    k, h = C.WinDLL("kernel32", use_last_error=True), C.WinDLL("hid", use_last_error=True)
    k.CreateFileW.restype = W.HANDLE
    k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    k.CreateEventW.restype = W.HANDLE
    k.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
    for f in (k.ReadFile, k.WriteFile):
        f.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, C.POINTER(Overlapped)]
    k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
    k.GetOverlappedResult.argtypes = [W.HANDLE, C.POINTER(Overlapped), C.POINTER(W.DWORD), W.BOOL]
    k.CancelIoEx.argtypes = [W.HANDLE, C.POINTER(Overlapped)]
    k.CloseHandle.argtypes = [W.HANDLE]
    h.HidD_FlushQueue.argtypes = [W.HANDLE]
    return k, h


class Head:
    """The scanner head's HID interface, with time limits so a missing table cannot hang us."""

    def __enter__(self):
        self.k, self.h = load()
        found = subprocess.check_output(["powershell", "-NoProfile", "-Command", FIND],
                                        text=True, stdin=subprocess.DEVNULL).split()
        if not found:
            raise OSError("scanner head not found; is it plugged in and powered?")
        path = "\\\\?\\" + found[0].replace("\\", "#") + "#" + HID_INTERFACE
        self.dev = self.k.CreateFileW(path, 0xC0000000, 3, None, 3, 0x40000000, None)
        if self.dev in (None, C.c_void_p(-1).value):
            raise OSError(f"could not open the scanner head (error {C.get_last_error()})")
        return self

    def __exit__(self, *exc):
        self.k.CloseHandle(self.dev)

    def _io(self, fn, buf, size, ms):
        ov = Overlapped()
        ov.hEvent = self.k.CreateEventW(None, True, False, None)
        try:
            if not fn(self.dev, buf, size, None, C.byref(ov)) and C.get_last_error() != 997:
                raise OSError(f"USB transfer failed (error {C.get_last_error()})")
            if self.k.WaitForSingleObject(ov.hEvent, ms) != 0:
                self.k.CancelIoEx(self.dev, C.byref(ov))
                self.k.WaitForSingleObject(ov.hEvent, 1000)
                raise OSError("no reply; is the table plugged into the scanner head?")
            got = W.DWORD()
            if not self.k.GetOverlappedResult(self.dev, C.byref(ov), C.byref(got), False):
                raise OSError(f"USB transfer failed (error {C.get_last_error()})")
            return got.value
        finally:
            self.k.CloseHandle(ov.hEvent)

    def command(self, pkt):
        self.h.HidD_FlushQueue(self.dev)
        self._io(self.k.WriteFile, C.create_string_buffer(pkt, 16), 16, 3000)
        rx = C.create_string_buffer(64)
        raw = rx.raw[:self._io(self.k.ReadFile, rx, 64, 4000)]
        reply = tt.find_reply(raw, pkt[12])
        if not reply:
            raise OSError(f"unexpected reply: {raw.hex(' ')}")
        return reply


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["version", "status", "stop", "zero", "move"])
    ap.add_argument("degrees", nargs="?", type=float)
    ap.add_argument("--hz", type=int, default=2000)
    ap.add_argument("--wait", action="store_true")
    a = ap.parse_args()
    if a.cmd == "move" and (a.degrees is None or not abs(a.degrees) <= 720):
        ap.error("move needs an angle between -720 and 720 degrees")
    if not 200 <= a.hz <= 8500:
        ap.error("--hz must be between 200 and 8500")
    try:
        with Head() as head:
            if a.cmd == "move":
                reply = tt.move(head, a.degrees, a.hz, a.wait, ask=Head.command)
            else:
                reply = head.command({"version": tt.VERSION, "status": tt.STATUS,
                                      "stop": tt.STOP, "zero": tt.ZERO}[a.cmd])
    except OSError as e:
        print(e)
        return 1
    print("reply:", reply.hex(" "))
    if a.cmd == "version":
        print("table:", reply[1:12].rstrip(b"\0").decode("ascii", "replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
