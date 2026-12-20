module pcr_non_moore_output (
    input wire clk,
    input wire data,
    output wire bad
);
  reg state;

  initial state = 1'b0;

  always @(posedge clk)
    state <= data;

  assign bad = state ^ data;
endmodule
