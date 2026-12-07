/*
 * Copyright (c) 2026
 * SPDX-License-Identifier: Apache-2.0
 *
 * Binasaur: a single learning neuron (perceptron) for Tiny Tapeout.
 *
 * The neuron has 4 inputs, 4 weights and a bias. It turns its output on when
 *
 *     w1*x1 + w2*x2 + w3*x3 + w4*x4 + bias > 0
 *
 * and learns with the perceptron rule: each time you press Learn and its
 * answer is wrong, it nudges the weights of the inputs that were on (and the
 * bias) by 1 towards the correct answer.
 *
 * Pins
 *   ui_in[3:0]  x1..x4   neuron inputs (switches 1-4)
 *   ui_in[4]    target   the correct answer for this example (switch 5)
 *   ui_in[5]    learn    flip on to learn from this example (switch 6)
 *   ui_in[6]    view     0 = show mistakes, 1 = show weights (switch 7)
 *   ui_in[7]    next     view 0: clear mistake count; view 1: next weight (switch 8)
 *   rst_n                forget everything (all weights back to 0)
 *
 *   uo_out[6:0] 7-segment display a-g
 *               view 0: mistakes since last clear (0-9, A-F, stops at F)
 *               view 1: size of the selected weight (0-8)
 *   uo_out[7]   decimal point
 *               view 0: the neuron's output (lit = 1)
 *               view 1: the selected weight is negative
 *
 *   uio_out[0]   neuron output
 *   uio_out[1]   the last Learn press was a mistake
 *   uio_out[4:2] selected weight: 0-3 = w1-w4, 4 = bias
 */

`default_nettype none

module tt_um_binasaur #(
    // The learn and next switches are sampled once every 2^TICK_BITS clocks
    // to ignore switch bounce. At 10 MHz, 14 bits is about 1.6 ms.
    parameter TICK_BITS = 14
) (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  // ---------------------------------------------------------------------------
  // Inputs
  // ---------------------------------------------------------------------------
  wire [3:0] x      = ui_in[3:0];
  wire       target = ui_in[4];
  wire       view   = ui_in[6];

  // Two-flop synchronisers for the two switches we look for edges on.
  reg [1:0] learn_sync;
  reg [1:0] next_sync;

  // Slow sampling tick for debouncing.
  reg [TICK_BITS-1:0] prescaler;
  wire tick = &prescaler;

  // A debounced switch only changes when two samples in a row agree.
  reg learn_sample, learn_level;
  reg next_sample,  next_level;

  wire learn_stable = (learn_sample == learn_sync[1]);
  wire next_stable  = (next_sample  == next_sync[1]);

  wire learn_press = tick & learn_stable & learn_sync[1] & ~learn_level;
  wire next_press  = tick & next_stable  & next_sync[1]  & ~next_level;

  // ---------------------------------------------------------------------------
  // The neuron: 4-bit signed weights (-8 to +7) and bias
  // ---------------------------------------------------------------------------
  reg signed [3:0] w1, w2, w3, w4, bias;

  // Sign-extend each weight to 7 bits; the sum can range from -40 to +35.
  wire signed [6:0] p1 = x[0] ? {{3{w1[3]}}, w1} : 7'sd0;
  wire signed [6:0] p2 = x[1] ? {{3{w2[3]}}, w2} : 7'sd0;
  wire signed [6:0] p3 = x[2] ? {{3{w3[3]}}, w3} : 7'sd0;
  wire signed [6:0] p4 = x[3] ? {{3{w4[3]}}, w4} : 7'sd0;
  wire signed [6:0] pb = {{3{bias[3]}}, bias};

  wire signed [6:0] total = p1 + p2 + p3 + p4 + pb;

  // Output is 1 when the total is above zero.
  wire y = ~total[6] & (total != 7'sd0);

  wire mistake = (y != target);

  // Add or subtract 1, but stop at +7 and -8 instead of wrapping around.
  function [3:0] nudge(input [3:0] w, input up);
    begin
      if (up)
        nudge = (w == 4'b0111) ? w : w + 4'd1;
      else
        nudge = (w == 4'b1000) ? w : w - 4'd1;
    end
  endfunction

  reg [3:0] mistakes;      // mistakes since last clear, stops at 15
  reg       last_mistake;  // was the last Learn press a mistake?
  reg [2:0] sel;           // which weight is shown in view 1

  always @(posedge clk) begin
    if (!rst_n) begin
      learn_sync   <= 2'b00;
      next_sync    <= 2'b00;
      prescaler    <= {TICK_BITS{1'b0}};
      learn_sample <= 1'b0;
      learn_level  <= 1'b0;
      next_sample  <= 1'b0;
      next_level   <= 1'b0;
      w1           <= 4'sd0;
      w2           <= 4'sd0;
      w3           <= 4'sd0;
      w4           <= 4'sd0;
      bias         <= 4'sd0;
      mistakes     <= 4'd0;
      last_mistake <= 1'b0;
      sel          <= 3'd0;
    end else begin
      learn_sync <= {learn_sync[0], ui_in[5]};
      next_sync  <= {next_sync[0],  ui_in[7]};
      prescaler  <= prescaler + 1'b1;

      if (tick) begin
        learn_sample <= learn_sync[1];
        next_sample  <= next_sync[1];
        if (learn_stable) learn_level <= learn_sync[1];
        if (next_stable)  next_level  <= next_sync[1];
      end

      // Perceptron learning rule
      if (learn_press) begin
        last_mistake <= mistake;
        if (mistake) begin
          if (x[0]) w1 <= nudge(w1, target);
          if (x[1]) w2 <= nudge(w2, target);
          if (x[2]) w3 <= nudge(w3, target);
          if (x[3]) w4 <= nudge(w4, target);
          bias <= nudge(bias, target);
          if (mistakes != 4'd15) mistakes <= mistakes + 4'd1;
        end
      end

      // Next: clear the mistake count, or step to the next weight
      if (next_press) begin
        if (view)
          sel <= (sel == 3'd4) ? 3'd0 : sel + 3'd1;
        else
          mistakes <= 4'd0;
      end
    end
  end

  // ---------------------------------------------------------------------------
  // Display
  // ---------------------------------------------------------------------------
  reg signed [3:0] shown_weight;
  always @(*) begin
    case (sel)
      3'd0:    shown_weight = w1;
      3'd1:    shown_weight = w2;
      3'd2:    shown_weight = w3;
      3'd3:    shown_weight = w4;
      default: shown_weight = bias;
    endcase
  end

  // Size of the weight, 0-8 (-8 becomes 8 as an unsigned number).
  wire [3:0] weight_size = shown_weight[3] ? (~shown_weight + 4'd1) : shown_weight;

  wire [3:0] digit = view ? weight_size : mistakes;
  wire       dp    = view ? shown_weight[3] : y;

  reg [6:0] seg;  // gfedcba, 1 = lit
  always @(*) begin
    case (digit)
      4'h0: seg = 7'b0111111;
      4'h1: seg = 7'b0000110;
      4'h2: seg = 7'b1011011;
      4'h3: seg = 7'b1001111;
      4'h4: seg = 7'b1100110;
      4'h5: seg = 7'b1101101;
      4'h6: seg = 7'b1111101;
      4'h7: seg = 7'b0000111;
      4'h8: seg = 7'b1111111;
      4'h9: seg = 7'b1101111;
      4'hA: seg = 7'b1110111;
      4'hB: seg = 7'b1111100;
      4'hC: seg = 7'b0111001;
      4'hD: seg = 7'b1011110;
      4'hE: seg = 7'b1111001;
      default: seg = 7'b1110001;  // F
    endcase
  end

  assign uo_out  = {dp, seg};
  assign uio_out = {3'b000, sel, last_mistake, y};
  assign uio_oe  = 8'b0001_1111;

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, uio_in, 1'b0};

endmodule
