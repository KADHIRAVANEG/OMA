`timescale 1ns/1ps
module tb_prbs7;
  reg clk=0;always #5 clk=~clk;
  reg reset=1,enable=0,inject=0;
  wire data;wire [63:0] bits;wire [31:0] errors;wire overflow;
  oma_prbs7 tx(clk,reset,enable,data);
  oma_prbs7_checker rx(clk,reset,enable,data^inject,bits,errors,overflow);
  integer i; reg [6:0] reference;reg [127:0] seen;
  initial begin
    reference=1;seen=0;
    for(i=0;i<127;i=i+1)begin
      if(reference==0 || seen[reference])$fatal(1,"PRBS period failure");
      seen[reference]=1;reference={reference[5:0],reference[6]^reference[5]};
    end
    if(reference!=1)$fatal(1,"PRBS period not 127");
    repeat(2)@(negedge clk); reset=0;enable=1;reference=1;
    for(i=0;i<1000;i=i+1)begin
      if(data!==reference[6])$fatal(1,"Independent reference mismatch");
      inject=(i==17 || i==950);
      reference={reference[5:0],reference[6]^reference[5]};
      @(negedge clk);
    end
    enable=0;inject=0;
    repeat(3)@(negedge clk);
    if(bits!=1000 || errors!=2 || overflow)$fatal(1,"Counter/gating mismatch");
    reset=1;@(negedge clk);
    if(bits!=0 || errors!=0)$fatal(1,"Reset mismatch");
    reset=0;
    // Force a boundary condition to verify saturation, not a physical event.
    rx.errors=32'hffffffff;enable=1;inject=1;
    @(negedge clk);
    if(errors!=32'hffffffff || !overflow)$fatal(1,"Saturation mismatch");
    $display("PASS: PRBS7 period, 1000 bits, 2 injected errors, valid gating, reset and saturation");
    $finish;
  end
endmodule
