# Protocol

RS-485, half duplex, **9600 baud, 8N1**. The PC sends a 16-byte command and the table answers with 16 bytes about 2 ms later. The table did not send anything unprompted in our captures.

![Packet layout](../images/packet.svg)

- `SUM` is the low byte of the sum of bytes 0 to 12.
- Multi-byte numbers are big-endian.
- The reply repeats the command's `CMD` and `TAG`, except for the version reply.

## Commands

| CMD | Purpose | Payload, bytes 3 to 11 | TAG |
|---|---|---|---|
| `E0` | Move | direction (1 = clockwise, 0 = back), steps (4 bytes), then zeros | `0A` |
| `E1` | Speed and motor settings | `00`, ramp (2), torque (1), microstep (1), start speed (2), cruise speed (2) | `0B` |
| `E2` | **Zero the step counter** | `00`, steps per turn (4), `01`, then zeros | `0A` |
| `E3` | Status | six zeros, `02`, two zeros | `32` |
| `E4` | Version | zeros | `5A` |

Complete examples:

```
Status             02 21 E3 00 00 00 00 00 00 02 00 00 32 3A 0D 0A
Version            02 21 E4 00 00 00 00 00 00 00 00 00 5A 61 0D 0A
Speed 2000 steps/s 02 21 E1 00 02 00 03 03 03 E8 07 D0 0B D9 0D 0A
Move +10 degrees   02 21 E0 01 00 00 0A 29 00 00 00 00 0A 41 0D 0A
Stop               02 21 E0 01 00 00 00 00 00 00 00 00 0A 0E 0D 0A
```

### Stopping

`E2` looks like a stop command but is not one. A 30° move took 4.0 s with or without an `E2` sent after 1 s. A new move replaces the running one, so **a move of zero steps is the way to stop**: the table reported idle about 0.1 s later, and we watched it stop partway through a 90° turn. A move ended this way is not added to the step counter.

### Steps and speed

With microstep setting 3, one turn is **93,656 steps** (260.16 per degree). Send `E1` before the first move after power-up, because the table appears to start on microstep setting 4.

Settings used in all our tests: ramp 512, torque 3, microstep 3, start speed 1000. Other values are untested.

## Replies

```
byte   0   1   2   3 4 5 6   7    8    9   10   11   12   13   14 15
      07  CMD  00  counter  dir  move  00  torq micr TAG  SUM  0D 0A
```

| Byte | Meaning |
|---|---|
| 3 to 6 | Step counter. It adds up movement in **both** directions, so it is not a position. It updates when a move finishes |
| 7 | Last direction: 1 = clockwise, 0 = back |
| 8 | 1 = moving, 0 = idle |
| 10, 11 | Torque and microstep settings. Inferred: they read 0 and 4 at power-up, and 3 and 3 after `E1` |

The version reply is different: after `07` comes ASCII text in bytes 1 to 10.

```
07 52 54 31 37 32 36 56 31 2E 32 00 5A BE 0D 0A    "RT1726V1.2"
```

## Missing first byte

With the DSD TECH SH-U11, every reply we looked at arrived without its first byte (`07`) and with a stray byte at the end. The likely cause is the adapter still holding the line when the table answers. Since `SUM` covers the missing byte, the script puts `07` back and accepts the reply only if the sum is right.
