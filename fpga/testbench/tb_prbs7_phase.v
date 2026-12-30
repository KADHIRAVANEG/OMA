`timescale 1ns/1ps
module tb_prbs7_phase;
  reg clk=0; always #5 clk=~clk;
  reg reset=1, tx_enable=0, valid=0, bit_in=0;
  wire bit_out, overflow;
  wire [63:0] bits;
  wire [31:0] errors;
  oma_prbs7 tx(clk,reset,tx_enable,bit_out);
  oma_prbs7_checker rx(clk,reset,valid,bit_in,bits,errors,overflow);

  // First seven observed bits 0000001; scalar recurrence b[n]=b[n-7]^b[n-6].
  // Index zero is the first wire bit. This vector is independent of both DUTs.
  localparam [0:126] PERIOD = 127'b0000001000001100001010001111001000101100111010100111110100001110001001001101101011011110110001101001011101110011001010101111111;

  task reset_pair;
    begin
      reset=1; valid=0; tx_enable=0;
      @(negedge clk);
      if (bits !== 64'd0 || errors !== 32'd0 || overflow !== 1'b0)
        $fatal(1,"Reset did not clear counters");
      reset=0;
    end
  endtask

  // Set the stimulus on a falling edge; the next rising edge samples it.
  task sample;
    input present;
    input value;
    begin
      valid=present; bit_in=value;
      @(negedge clk);
    end
  endtask

  task check_counts;
    input [63:0] expected_bits;
    input [31:0] expected_errors;
    begin
      if (bits !== expected_bits || errors !== expected_errors || overflow !== 1'b0)
        $fatal(1,"Expected %0d bits / %0d errors, observed %0d / %0d, overflow=%b",
          expected_bits,expected_errors,bits,errors,overflow);
    end
  endtask

  integer phase, i;
  initial begin
    @(negedge clk);

    // Compare actual TX ordering and phase hold with an independent input vector.
    reset_pair;
    for (i=0;i<254;i=i+1) begin
      if (i==37) begin
        tx_enable=0;
        repeat (3) begin
          if (bit_out !== PERIOD[i%127]) $fatal(1,"TX did not hold phase");
          sample(0,~PERIOD[i%127]);
          check_counts(64'd37,32'd0);
        end
      end
      if (bit_out !== PERIOD[i%127]) $fatal(1,"TX vector mismatch at %0d",i);
      tx_enable=1;
      sample(1,PERIOD[i%127]);
    end
    check_counts(64'd254,32'd0);

    // Independent initial receiver phase: every nonzero cyclic offset of a
    // maximal-length 127-bit binary sequence differs in exactly 64 positions.
    for (phase=0;phase<127;phase=phase+1) begin
      reset_pair;
      for (i=0;i<127;i=i+1) sample(1,PERIOD[(i+phase)%127]);
      check_counts(64'd127,phase==0 ? 32'd0 : 32'd64);
    end

    // A single substituted aligned bit is not a phase loss.
    reset_pair;
    for (i=0;i<127;i=i+1) sample(1,PERIOD[i]^(i==37));
    check_counts(64'd127,32'd1);

    // Source advances across one omitted-valid sample, receiver does not.
    // The omission itself is not evaluated. The ensuing 127 valid samples
    // compare with a shifted expected pattern; no automatic recovery is assumed.
    reset_pair;
    for (i=0;i<37;i=i+1) sample(1,PERIOD[i]);
    sample(0,PERIOD[37]);
    check_counts(64'd37,32'd0);
    for (i=38;i<165;i=i+1) sample(1,PERIOD[i%127]);
    check_counts(64'd164,32'd64);

    $display("PASS: independent PRBS7 vector; 127 offsets, aligned pauses, substitution and omitted-valid phase slip");
    $finish;
  end
endmodule
