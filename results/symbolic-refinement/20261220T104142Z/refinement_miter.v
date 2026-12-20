module pcr_projection_refinement_miter (
    input wire [1:0] concrete_count,
    input wire [3:0] concrete_payload,
    input wire [1:0] abstract_count,
    output wire init_violation,
    output wire step_violation,
    output wire bad_violation,
    output wire violation
);
  wire relation = concrete_count == abstract_count;
  wire [1:0] concrete_count_next =
      concrete_count < 2'b10 ? concrete_count + 2'b01 : 2'b10;
  wire [1:0] abstract_count_next =
      abstract_count < 2'b10 ? abstract_count + 2'b01 : 2'b10;
  wire concrete_bad = concrete_count == 2'b11;
  wire abstract_bad = abstract_count == 2'b11;

  assign init_violation = 1'b0;
  assign step_violation = relation && concrete_count_next != abstract_count_next;
  assign bad_violation = relation && concrete_bad && !abstract_bad;
  assign violation = init_violation || step_violation || bad_violation;
endmodule
