#!/usr/bin/env python3
"""Drive a Shining 3D EinScan-SP turntable from a PC over RS-485, without the scanner head.

    python turntable_rs485.py COM7 scan            # find the table (no movement)
    python turntable_rs485.py COM7 status
    python turntable_rs485.py COM7 move 90 --wait  # degrees, + is clockwise
    python turntable_rs485.py COM7 move -90 --hz 5000
    python turntable_rs485.py COM7 stop            # end a move early
    python turntable_rs485.py COM7 zero            # reset the step counter
    python turntable_rs485.py --selftest           # no hardware needed

On Linux use a port such as /dev/ttyUSB0. Needs: pip install pyserial
The packet format is described in docs/PROTOCOL.md.
"""
import argparse
import sys
import time

STEPS_PER_REV = 93656  # measured with microstep setting 3, which speed_packet() selects
BAUDS = [9600, 115200, 57600, 38400, 19200, 230400, 250000, 128000, 256000,
         100000, 76800, 14400, 4800, 2400]  # 9600 is the measured speed; the rest are for scan
REPLY_WAIT_S = 0.4


def packet(cmd, body=(), tag=0):
    p = [0x02, 0x21, cmd] + (list(body) + [0] * 9)[:9] + [tag]
    return bytes(p + [sum(p) & 0xFF, 0x0D, 0x0A])


VERSION = packet(0xE4, tag=0x5A)
STATUS = packet(0xE3, [0, 0, 0, 0, 0, 0, 2], tag=0x32)
ZERO = packet(0xE2, [0, *STEPS_PER_REV.to_bytes(4, "big"), 1], tag=0x0A)  # does NOT stop a move


def speed_packet(hz):
    """Cruise speed in steps/s, plus ramp 512, torque 3 and microstep setting 3."""
    return packet(0xE1, [0, 2, 0, 3, 3, *min(1000, hz).to_bytes(2, "big"),
                         *hz.to_bytes(2, "big")], tag=0x0B)


def move_packet(deg):
    steps = int(abs(deg) * STEPS_PER_REV / 360)
    return packet(0xE0, [int(deg >= 0), *steps.to_bytes(4, "big")], tag=0x0A)


STOP = move_packet(0)  # a new move replaces the running one, so zero steps ends it


def find_reply(buf, tag):
    """Find a valid 16-byte reply, skipping noise and any echo of our own packet.

    Some adapters lose the first byte (always 07) of a reply. It is put back here, and
    the reply is accepted only if its checksum, which covers that byte, is right.
    """
    for i in range(len(buf) - 14):
        for f in (buf[i:i + 16], b"\x07" + buf[i:i + 15]):
            if (len(f) == 16 and f[0] == 0x07 and f[12] == tag and f[14:] == b"\r\n"
                    and sum(f[:13]) & 0xFF == f[13]):
                return f
    return None


def ask(port, pkt):
    """Send one packet. Returns (valid reply or None, every byte received)."""
    port.reset_input_buffer()
    port.write(pkt)
    port.flush()
    buf, end = b"", time.monotonic() + REPLY_WAIT_S + 320 / port.baudrate
    while time.monotonic() < end:
        buf += port.read(64)
        reply = find_reply(buf, pkt[12])
        if reply:
            return reply, buf
    return None, buf


def command(port, pkt):
    """Send one packet and return its reply, or raise OSError if there is no valid one."""
    reply, raw = ask(port, pkt)
    if not reply:
        raise OSError(f"no valid reply; received: {raw.hex(' ') or 'nothing'}")
    return reply


def open_port(name, baud=9600, parity="N"):
    import serial
    return serial.Serial(name, baud, parity=parity, timeout=0.02, write_timeout=2)


def is_moving(status_reply):
    return status_reply[8] == 1


def move(port, deg, hz=2000, wait=True, ask=command):
    """Turn by deg degrees (+ is clockwise) and, if wait is true, return once stopped."""
    ask(port, speed_packet(hz))
    reply = ask(port, move_packet(deg))
    limit = time.monotonic() + abs(deg) * STEPS_PER_REV / 360 / min(hz, 1000) + 10
    while wait:
        time.sleep(0.2)
        reply = ask(port, STATUS)
        if not is_moving(reply):
            break
        if time.monotonic() > limit:
            raise OSError("table is still moving long after it should have stopped")
    return reply


def scan(open_at):
    for parity in "NE":
        for baud in BAUDS:
            try:
                port = open_at(baud, parity)
            except (ValueError, OSError) as e:
                if baud == BAUDS[0]:
                    raise
                print(f"{baud:>7} 8{parity}1  adapter refused this speed: {e}")
                continue
            with port:
                for _ in range(2):
                    reply, raw = ask(port, VERSION)
                    if reply:
                        name = reply[1:12].rstrip(b"\0").decode("ascii", "replace")
                        print(f"{baud:>7} 8{parity}1  FOUND: {name}")
                        return baud, parity
                other = raw.replace(VERSION, b"")
                note = f"unrecognised bytes: {other.hex(' ')}" if other else "nothing"
                print(f"{baud:>7} 8{parity}1  {note}")
    print("No reply. Check the table's power and ground, then try swapping A and B.")
    return None


def selftest():
    assert VERSION.hex() == "0221e40000000000000000005a610d0a"
    assert STATUS.hex() == "0221e3000000000000020000323a0d0a"
    assert speed_packet(2000).hex() == "0221e1000200030303e807d00bd90d0a"
    assert STOP.hex() == "0221e0010000000000000000 0a0e0d0a".replace(" ", "")
    assert move_packet(-10)[3] == 0 and move_packet(10)[4:8] == (2601).to_bytes(4, "big")
    real = bytes.fromhex("0752543137323656312E32005ABE0D0A")  # captured from the table
    clipped = bytes.fromhex("e30000000000000000000432200d0a55")  # first byte lost by adapter
    assert find_reply(clipped, 0x32) == b"\x07" + clipped[:15]
    assert find_reply(clipped.replace(b"\x04", b"\x05"), 0x32) is None
    assert find_reply(real[:13] + b"\0\r\n", 0x5A) is None

    class Fake:
        def __init__(self, baud, parity):
            self.baudrate, self.ok, self.q = baud, (baud, parity) == (57600, "N"), b""

        def __enter__(self): return self
        def __exit__(self, *a): pass
        def reset_input_buffer(self): self.q = b""
        def flush(self): pass
        def write(self, d): self.q = d + (b"\x00\xff" + real if self.ok else b"\x80")
        def read(self, n):
            out, self.q = self.q[:5], self.q[5:]
            return out

    assert scan(Fake) == (57600, "N")  # simulated table, deliberately at another speed
    print("selftest passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", nargs="?")
    ap.add_argument("cmd", nargs="?", choices=["scan", "status", "stop", "zero", "move"])
    ap.add_argument("degrees", nargs="?", type=float)
    ap.add_argument("--hz", type=int, default=2000,
                    help="move speed in steps/s, 200-8500 (default 2000 = 47 s per turn)")
    ap.add_argument("--wait", action="store_true", help="wait until the move has finished")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--parity", default="N", choices=["N", "E"])
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.port or not a.cmd:
        ap.error("give a port and a command")
    if a.cmd == "move" and (a.degrees is None or not abs(a.degrees) <= 720):
        ap.error("move needs an angle between -720 and 720 degrees")
    if not 200 <= a.hz <= 8500:
        ap.error("--hz must be between 200 and 8500")
    if a.cmd == "scan":
        return 0 if scan(lambda baud, parity: open_port(a.port, baud, parity)) else 1
    try:
        with open_port(a.port, a.baud, a.parity) as port:
            if a.cmd == "move":
                reply = move(port, a.degrees, a.hz, a.wait)
            else:
                reply = command(port, {"status": STATUS, "stop": STOP, "zero": ZERO}[a.cmd])
    except OSError as e:
        print(e)
        return 1
    print("reply:", reply.hex(" "))
    if reply[1] == 0xE3:
        print("moving" if is_moving(reply) else "idle",
              "- step counter", int.from_bytes(reply[3:7], "big"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
