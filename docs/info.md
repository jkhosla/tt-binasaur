<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

Binasaur is a single artificial neuron (a *perceptron*) that learns from examples.

It has 4 inputs (x1 to x4), and stores a **weight** for each input plus a **bias**. Each one is a number from −8 to +7. To decide its answer, the neuron adds up the weights of the inputs that are on, plus the bias:

```
total = w1·x1 + w2·x2 + w3·x3 + w4·x4 + bias
```

If the total is above 0, the output is 1. Otherwise it is 0.

All weights start at 0, so at first the neuron always answers 0. You teach it by showing it examples. For each one, you set the inputs, set the correct answer, and flip **learn**. If the neuron got it wrong, it changes its weights using the *perceptron learning rule*:

| Its answer | Correct answer | What it changes |
|---|---|---|
| right | — | nothing |
| 0 | 1 | adds 1 to the weight of every input that was on, and to the bias |
| 1 | 0 | subtracts 1 from the weight of every input that was on, and from the bias |

Weights stop at −8 and +7 instead of wrapping around.

Go through all your examples again and again. When a full round passes with no mistakes, the neuron has learned the rule.

One neuron can learn any rule where a single straight line (a flat cut, with more inputs) separates the 1 answers from the 0 answers, such as AND, OR, or "at least 3 inputs on". It can never learn **XOR** (output 1 when exactly one of two inputs is on), which needs two lines. This limit is why real neural networks use many neurons in layers.

The learn and next switches are debounced by sampling them every 2^14 clocks (about 1.6 ms at 10 MHz).

## How to test

Set the clock to 10 MHz and press reset. All weights are now 0.

**Switches:**

| Switch | Pin | Use |
|---|---|---|
| 1–4 | ui[0]–ui[3] | inputs x1–x4 |
| 5 | ui[4] | the correct answer for this example |
| 6 | ui[5] | learn: flip on, then off, to learn from this example |
| 7 | ui[6] | view: off = mistakes, on = weights |
| 8 | ui[7] | next: flip on, then off. View off: clears the mistake count. View on: shows the next weight |

**Display:**

- **View off:** the digit is the number of mistakes since you last cleared it (0–9, then A–F; it stops at F). The **decimal point** is the neuron's output for the inputs set right now.
- **View on:** the digit is the size of one weight, and the **decimal point** means it is negative. Each flip of next steps through w1, w2, w3, w4, bias, then back to w1. The selected weight number (0–4) is also on uio[4:2].

**Teach it AND (using inputs 1 and 2, leave 3 and 4 off):**

1. Flip next to clear the mistake count.
2. For each row below, set switches 1, 2 and 5, then flip learn on and off:

   | Switch 1 | Switch 2 | Switch 5 (answer) |
   |---|---|---|
   | off | off | off |
   | off | on | off |
   | on | off | off |
   | on | on | on |

3. Look at the display. If it shows more than 0 mistakes, go back to step 1 and do another round.
4. When a round ends with 0 mistakes, it has learned AND. Try each row again without flipping learn: the decimal point lights only when switches 1 and 2 are both on.

**Then try:**

- Turn view on and step through the weights to see what it learned.
- Press reset and teach it **OR** (answer on unless both switches are off).
- Press reset and teach it **XOR** (answer on when exactly one switch is on). It never gets a round to 0 mistakes.

## External hardware

None. The design uses the DIP switches and 7-segment display on the Tiny Tapeout demo board.
