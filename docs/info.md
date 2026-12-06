<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project is a single 2-input AND gate, drawn in Wokwi.

Input pins `ui_in[0]` and `ui_in[1]` feed the two inputs of the AND gate,
and the gate's output drives `uo_out[0]`. The output is high only when
both inputs are high:

| ui_in[0] | ui_in[1] | uo_out[0] |
|----------|----------|-----------|
| 0        | 0        | 0         |
| 0        | 1        | 0         |
| 1        | 0        | 0         |
| 1        | 1        | 1         |

Inputs `ui_in[4]`–`ui_in[7]` are wired straight through to
`uo_out[4]`–`uo_out[7]`, as in the original template. The clock and reset
are not used.

## How to test

1. Set all input switches to OFF. Segment A (the top segment) of the
   7-segment display should be off.
2. Turn on switch 1 (`ui_in[0]`) only. Segment A stays off.
3. Turn on switch 2 (`ui_in[1]`) only. Segment A stays off.
4. Turn on both switch 1 and switch 2. Segment A lights up.

Switches 5–8 light the other display segments directly and can be left OFF.

## External hardware

None. The design uses the DIP switches and the 7-segment display on the
Tiny Tapeout demo board.
