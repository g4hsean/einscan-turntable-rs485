# How it was worked out

1. **Commands.** The scanner head shows up on USB as a HID device (`0483:5750`). Its 16-byte command format was already known from studying the vendor's Windows software.
2. **Who answers?** With the table unplugged from the head, commands were accepted but nothing replied. With it plugged in, replies came back in about 120 ms, including the text `RT1726V1.2`. So the table has its own controller.
3. **What is the link?** The board has a microcontroller without USB and an SN65HVD72 chip next to the socket. The link had to be RS-485.
4. **Speed and content.** While a script sent status queries, an oscilloscope on the R56 pad (wire B) caught both sides of the conversation.

![Query, then the reply about 2 ms later, 20 ms per division](../images/scope-query-and-reply.jpg)

The query and reply each last about 17 ms. That is 16 bytes at 9600 baud.

![Start of the query, 1 ms per division](../images/scope-first-bytes.jpg)

Zoomed in, the narrowest pulses are about 104 µs, which is one bit at 9600 baud. (The cursors in the photo are roughly placed and read 120 µs.) The visible bits decode to `02 21 E3 00 00`, the same bytes sent over USB. The head passes commands straight through.

![The same bytes drawn out](../images/decoded-query.svg)

5. **Pinout.** A continuity test from the R56 pads and ground to the J8 contacts gave A, B and GND. The remaining contact is 12 V.
6. **Direct cable.** The first status query over the new cable got an answer, with one byte missing. See [Protocol](PROTOCOL.md#missing-first-byte).

## Dead ends

- The vendor software also contains serial-port code for a G-code turntable. That is a different table, and its settings do not apply here.
- The scanner firmware in the vendor's installer did not match the version in our scanner head, so its details could not be relied on. Measuring the cable settled the question.
- We first took `E2` for a stop command. Timing it showed otherwise.
