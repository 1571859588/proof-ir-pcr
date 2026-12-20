module pcr_projection_abstract (
    input wire clk,
    input wire rst_n,
    output wire bad
);
  reg [1:0] count;

  initial count = 2'b00;

  always @(posedge clk) begin
    if (!rst_n)
      count <= 2'b00;
    else if (count < 2'b10)
      count <= count + 2'b01;
    else
      count <= 2'b10;
  end

  assign bad = (count == 2'b11);
endmodule
