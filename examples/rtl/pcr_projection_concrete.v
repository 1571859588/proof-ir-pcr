module pcr_projection_concrete (
    input wire clk,
    input wire rst_n,
    input wire [3:0] payload_in,
    output wire bad
);
  reg [1:0] count;
  reg [3:0] payload;

  initial begin
    count = 2'b00;
    payload = 4'b0000;
  end

  always @(posedge clk) begin
    if (!rst_n) begin
      count <= 2'b00;
      payload <= 4'b0000;
    end else begin
      payload <= payload_in;
      if (count < 2'b10)
        count <= count + 2'b01;
      else
        count <= 2'b10;
    end
  end

  assign bad = (count == 2'b11);
endmodule
