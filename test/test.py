# SPDX-FileCopyrightText: © 2026
# SPDX-License-Identifier: Apache-2.0
#
# Tests for the single learning neuron.
# A Python model of the neuron learns alongside the chip, and after every
# Learn press the chip must agree with the model.

import os

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, Timer

CLOCK_NS = 100        # 10 MHz
GATE_LEVEL = os.environ.get("GATES") == "yes"
# The gate-level netlist has the real debounce (TICK_BITS = 14 in project.v).
# The RTL testbench sets TICK_BITS to 4 so the tests run quickly (see tb.v).
TICK_BITS = 14 if GATE_LEVEL else 4
# Hold each switch for 3 debounce ticks so two samples in a row agree.
HOLD_CYCLES = 3 * (2 ** TICK_BITS) + 10

# 7-segment patterns (gfedcba) back to the digit they show
SEG_TO_DIGIT = {
    0b0111111: 0x0, 0b0000110: 0x1, 0b1011011: 0x2, 0b1001111: 0x3,
    0b1100110: 0x4, 0b1101101: 0x5, 0b1111101: 0x6, 0b0000111: 0x7,
    0b1111111: 0x8, 0b1101111: 0x9, 0b1110111: 0xA, 0b1111100: 0xB,
    0b0111001: 0xC, 0b1011110: 0xD, 0b1111001: 0xE, 0b1110001: 0xF,
}

LEARN_BIT = 5
VIEW_BIT = 6
NEXT_BIT = 7


class NeuronModel:
    """What the chip should be doing, in plain Python."""

    def __init__(self):
        self.w = [0, 0, 0, 0]
        self.bias = 0
        self.mistakes = 0

    def output(self, x):
        total = self.bias + sum(self.w[i] for i in range(4) if (x >> i) & 1)
        return 1 if total > 0 else 0

    @staticmethod
    def _nudge(value, up):
        return min(value + 1, 7) if up else max(value - 1, -8)

    def learn(self, x, target):
        if self.output(x) != target:
            for i in range(4):
                if (x >> i) & 1:
                    self.w[i] = self._nudge(self.w[i], target)
            self.bias = self._nudge(self.bias, target)
            self.mistakes = min(self.mistakes + 1, 15)
            return True
        return False


async def wait_cycles(dut, n):
    # A Timer is much faster to simulate than counting clock edges one by one.
    await Timer(n * CLOCK_NS, "ns")
    await ClockCycles(dut.clk, 1)


async def reset(dut):
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 10)


def set_example(dut, x, target=0, view=0):
    dut.ui_in.value = (x & 0xF) | (target << 4) | (view << VIEW_BIT)


async def press(dut, bit):
    """Flip a switch on, then off, holding each long enough to pass the debouncer."""
    await ClockCycles(dut.clk, 1)   # let any new switch settings take effect first
    value = int(dut.ui_in.value)
    dut.ui_in.value = value | (1 << bit)
    await wait_cycles(dut, HOLD_CYCLES)
    dut.ui_in.value = value & ~(1 << bit)
    await wait_cycles(dut, HOLD_CYCLES)


def chip_output(dut):
    return int(dut.uio_out.value) & 1


def chip_digit(dut):
    seg = int(dut.uo_out.value) & 0x7F
    assert seg in SEG_TO_DIGIT, f"display shows an unknown pattern {seg:07b}"
    return SEG_TO_DIGIT[seg]


def chip_dp(dut):
    return (int(dut.uo_out.value) >> 7) & 1


async def read_weights(dut):
    """Switch to view 1 and step through w1-w4 and bias on the display."""
    set_example(dut, 0, 0, view=1)
    await ClockCycles(dut.clk, 5)
    weights = []
    for i in range(5):
        assert (int(dut.uio_out.value) >> 2) & 0b111 == i
        size = chip_digit(dut)
        weights.append(-size if chip_dp(dut) else size)
        await press(dut, NEXT_BIT)
    # Five presses bring the selection back round to w1.
    assert (int(dut.uio_out.value) >> 2) & 0b111 == 0
    set_example(dut, 0, 0, view=0)
    await ClockCycles(dut.clk, 5)
    return weights


async def teach(dut, model, examples, max_rounds):
    """Show every example once per round until a round has no mistakes.
    Returns the number of mistakes in each round."""
    history = []
    for _ in range(max_rounds):
        set_example(dut, 0)
        await press(dut, NEXT_BIT)          # clear the mistake count
        model.mistakes = 0
        assert chip_digit(dut) == 0

        for x, target in examples:
            set_example(dut, x, target)
            await ClockCycles(dut.clk, 5)
            assert chip_output(dut) == model.output(x), f"output differs before learning x={x:04b}"
            was_mistake = model.learn(x, target)
            await press(dut, LEARN_BIT)
            assert ((int(dut.uio_out.value) >> 1) & 1) == int(was_mistake)
            assert chip_digit(dut) == model.mistakes
            assert chip_output(dut) == model.output(x), f"output differs after learning x={x:04b}"

        history.append(model.mistakes)
        if model.mistakes == 0:
            break
    return history


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, CLOCK_NS, "ns").start())
    await reset(dut)


def table(func, inputs=2):
    return [(x, func(x)) for x in range(2 ** inputs)]


@cocotb.test()
async def test_starts_blank(dut):
    await start(dut)
    assert int(dut.uio_oe.value) == 0b0001_1111
    assert chip_digit(dut) == 0
    for x in range(16):
        set_example(dut, x)
        await ClockCycles(dut.clk, 2)
        assert chip_output(dut) == 0, "a blank neuron should always answer 0"
    assert await read_weights(dut) == [0, 0, 0, 0, 0]


@cocotb.test()
async def test_learns_and(dut):
    await start(dut)
    model = NeuronModel()
    examples = table(lambda x: int(x == 0b11))
    history = await teach(dut, model, examples, max_rounds=20)
    dut._log.info(f"AND: mistakes per round {history}, weights {model.w} bias {model.bias}")
    assert history[-1] == 0, "the neuron should learn AND"
    for x, target in examples:
        set_example(dut, x)
        await ClockCycles(dut.clk, 2)
        assert chip_output(dut) == target
    assert await read_weights(dut) == model.w + [model.bias]


@cocotb.test()
async def test_learns_or(dut):
    await start(dut)
    model = NeuronModel()
    examples = table(lambda x: int(x != 0))
    history = await teach(dut, model, examples, max_rounds=20)
    dut._log.info(f"OR: mistakes per round {history}, weights {model.w} bias {model.bias}")
    assert history[-1] == 0, "the neuron should learn OR"
    assert await read_weights(dut) == model.w + [model.bias]


# The next two tests need hundreds of Learn presses. With the real debounce
# that takes a very long time in the gate-level simulation, so they only run
# in the RTL test.
@cocotb.test(skip=GATE_LEVEL)
async def test_learns_at_least_three(dut):
    await start(dut)
    model = NeuronModel()
    examples = table(lambda x: int(bin(x).count("1") >= 3), inputs=4)
    history = await teach(dut, model, examples, max_rounds=20)
    dut._log.info(f"3-of-4: mistakes per round {history}, weights {model.w} bias {model.bias}")
    assert history[-1] == 0, "the neuron should learn 'at least 3 switches on'"


@cocotb.test()
async def test_cannot_learn_xor(dut):
    await start(dut)
    model = NeuronModel()
    examples = table(lambda x: int(x in (0b01, 0b10)))
    history = await teach(dut, model, examples, max_rounds=6)
    dut._log.info(f"XOR: mistakes per round {history}")
    assert all(m > 0 for m in history), "one neuron should never get XOR fully right"


@cocotb.test(skip=GATE_LEVEL)
async def test_weights_stop_at_limits(dut):
    await start(dut)
    model = NeuronModel()
    # Repeat a set of examples many times to push the weights up as far as
    # they go, then repeat an opposite example to push them back down.
    for _ in range(12):
        for x, target in [(0b0001, 1), (0b0000, 0), (0b1110, 1)]:
            set_example(dut, x, target)
            model.learn(x, target)
            await press(dut, LEARN_BIT)
    assert await read_weights(dut) == model.w + [model.bias]
    for _ in range(12):
        for x, target in [(0b1111, 0)]:
            set_example(dut, x, target)
            model.learn(x, target)
            await press(dut, LEARN_BIT)
    weights = await read_weights(dut)
    assert weights == model.w + [model.bias]
    assert all(-8 <= w <= 7 for w in weights)
