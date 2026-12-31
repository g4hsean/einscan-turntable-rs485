# Hardware

Board marking: `S2-STPmotor_TMC-V1.0`. The version command returns `RT1726V1.2`.

| Part | What it is |
|---|---|
| U1 | STM32F410RBT6 microcontroller. It has no USB hardware |
| U9 | TMC2130-LA stepper motor driver |
| U8 | Marked `HVD72`: TI SN65HVD72, 3.3 V half-duplex RS-485 transceiver, rated to 250 kbit/s |
| J8 | USB-B shaped socket carrying RS-485 and 12 V |
| U6 | Empty footprint, similar in size to an FT232RL USB-serial chip |
| R56 | Empty footprint for a resistor across the A and B lines. A handy place to probe the bus |

![Left side of the board](../images/board-left.jpg)
![Right side of the board](../images/board-right.jpg)

## RS-485 chip

![SN65HVD72 and the R56 pads](../images/rs485-chip-hvd72.jpg)

Pin 5 is GND, 6 is A, 7 is B and 8 is the 3.3 V supply. In this photo the left R56 pad is A and the right pad is B.

## Power

Running from the scanner head, the large 220 µF 35 V capacitor measured **11.90 V**. Its negative side is ground.
