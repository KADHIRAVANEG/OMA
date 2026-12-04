// Copyright © 2026 Kadhiravan EG. All Rights Reserved.
// Portable synchronous PRBS7 unit. No physical FPGA pin mapping is implied.
module oma_prbs7(input wire clk, input wire reset, input wire enable, output wire bit_out);
  reg [6:0] state;
  assign bit_out = state[6];
  always @(posedge clk) begin
    if (reset) state <= 7'b0000001;
    else if (enable) state <= {state[5:0], state[6] ^ state[5]};
  end
endmodule

module oma_prbs7_checker(
  input wire clk, input wire reset, input wire valid, input wire bit_in,
  output reg [63:0] evaluated_bits, output reg [31:0] errors,
  output reg overflow
);
  wire expected;
  oma_prbs7 expected_pattern(clk,reset,valid,expected);
  always @(posedge clk) begin
    if (reset) begin evaluated_bits <= 0; errors <= 0; overflow <= 0; end
    else if (valid) begin
      if (&evaluated_bits) overflow <= 1;
      else evaluated_bits <= evaluated_bits + 1'b1;
      if (bit_in != expected) begin
        if (&errors) overflow <= 1;
        else errors <= errors + 1'b1;
      end
    end
  end
endmodule
