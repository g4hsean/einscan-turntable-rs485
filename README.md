# EinScan-SP turntable over RS-485, without the scanner head

Control a Shining 3D EinScan-SP turntable directly from a PC with a cheap USB-to-RS485 adapter, a 12 V supply and a cut USB cable. Useful if the scanner head has died, or if you want a precise motorised turntable for photogrammetry or product photos.

> [!CAUTION]
> The turntable's socket looks like USB-B, but it is **not USB**. It carries **12 V**. Never plug the table, or the cable you make here, into a computer, hub, printer or phone. Label the cable "12 V - TURNTABLE ONLY".

![Turntable circuit board](images/board-front.jpg)

## What you need

- A USB-to-RS485 adapter with A, B and GND terminals. Used here: **DSD TECH SH-U11**, USB-A with an FTDI FT232R chip ([Amazon.ca](https://www.amazon.ca/DSD-RS485-Converter-Compatible-Windows/dp/B07B416CPK)).
- A 12 V DC supply. The scanner's own supply is 12 V, 3.33 A, centre-positive.
- A USB A-to-B cable you can cut. Used here: **Amazon Basics USB-A to USB-B 2.0, 10 ft (3 m)**. Ours had the standard red, white, green and black wires.
- An inline 2 A fuse.
- A multimeter.
- Python 3 and `pip install pyserial`.

<img src="images/adapter-box.jpg" alt="Box of the DSD TECH SH-U11 USB to RS485/RS422 adapter" width="300">

## Pinout

![Pinout of the socket and plug](images/pinout.svg)

## Wiring

![Wiring diagram](images/wiring.svg)

| Wire | Goes to |
|---|---|
| Green (A) | Adapter A+ (terminal 1 on the SH-U11) |
| White (B) | Adapter B- (terminal 2) |
| Black (GND) | Adapter GND (terminal 5) **and** supply negative |
| Red (12 V) | Supply positive through the fuse. **Never the adapter** |
| Shield | Nothing. Trim it back and tape it |

1. Cut off the USB-A end and strip the four wires.
2. With no power, check each wire against its plug contact. Cheap cables do not always use the standard colours. Make sure no two wires are shorted.
3. Power the supply and measure at the plug **before** connecting the table: +12 V on pin 1, 0 V on pin 4.
4. Switch off, connect the table and the adapter, then switch on.

| Adapter terminals | Labels on the back | Cable wires |
|---|---|---|
| ![Adapter front](images/adapter-front.jpg) | ![Adapter labels](images/adapter-labels.jpg) | ![Cut USB cable](images/cable-wires.jpg) |

## Use

Replace `COM7` with your port (`/dev/ttyUSB0` or similar on Linux).

```
python turntable_rs485.py COM7 scan             # find the table, no movement
python turntable_rs485.py COM7 status
python turntable_rs485.py COM7 move 90 --wait   # + is clockwise
python turntable_rs485.py COM7 move -90 --hz 5000
python turntable_rs485.py COM7 stop             # end a move early
python turntable_rs485.py COM7 zero             # reset the step counter
python examples/step_and_shoot.py COM7 --steps 36 --pause 2
```

The default speed is about 47 seconds per turn; `--hz 5000` is about 19 seconds.

From Python:

```python
import turntable_rs485 as tt
with tt.open_port("COM7") as port:
    tt.move(port, 45)
```

`turntable_usb.py` sends the same commands through a working scanner head's USB port (Windows).

## What has been tested

One EinScan-SP table: board `S2-STPmotor_TMC-V1.0`, reported version `RT1726V1.2`, on Windows.

| Test over the direct cable | Result |
|---|---|
| Version and status | Works |
| Full 360° turn at 2000 steps/s | Works, about 47 s |
| Backward moves, and moves at 5000 steps/s | Work |
| `stop` at 2000 and 5000 steps/s | Works. Reports idle within about 0.2 s; also confirmed by eye at 2000 |
| `zero` | Works |
| Above 5000 steps/s | Not tested on the direct cable; 8500 worked through the scanner head |
| `turntable_usb.py` in this form | Not tested. An earlier read-only version of its USB code, and the same move packets, worked |
| Linux, macOS, other EinScan models | Not tested |

Reports from other tables are welcome. Please include your board name and the `scan` output.

## More

- [Protocol](docs/PROTOCOL.md): packet format, commands and replies
- [Hardware](docs/HARDWARE.md): what is on the board
- [How it was worked out](docs/HOW_IT_WAS_DONE.md): scope captures and dead ends

Unofficial, and not connected with Shining 3D. No Shining 3D software or firmware is included. Use at your own risk: wiring mistakes can damage your equipment. Code and documentation are under the [MIT licence](LICENSE).
