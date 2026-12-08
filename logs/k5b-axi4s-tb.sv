// K5b: axi4s_checker with planted faults (COUNT_ONLY). Two instances: the
// default P (TREADY present) and one without TREADY.
module tb;
  import fw_proto_axi4s_defs_pkg::*;
  localparam axi4s_param_t PS = '{DATA_W: 32, ID_W: 0, DEST_W: 0, USER_W: 0,
                                  HAS_KEEP: 1, HAS_STRB: 1, HAS_LAST: 1, HAS_READY: 1};
  localparam axi4s_param_t PNR = '{DATA_W: 32, ID_W: 0, DEST_W: 0, USER_W: 0,
                                   HAS_KEEP: 1, HAS_STRB: 1, HAS_LAST: 1, HAS_READY: 0};
  logic clk = 0, rstn = 0;
  always #5 clk = ~clk;
  logic tv=0, tr=1, tl=0; logic [31:0] td=0; logic [3:0] ts=4'hf, tk=4'hf;
  axi4s_checker #(.P(PS), .COUNT_ONLY(1)) u(.aclk(clk),.aresetn(rstn),.tvalid(tv),.tready(tr),
    .tdata(td),.tstrb(ts),.tkeep(tk),.tlast(tl),.tid('0),.tdest('0),.tuser('0));
  axi4s_checker #(.P(PNR), .COUNT_ONLY(1)) n(.aclk(clk),.aresetn(rstn),.tvalid(tv),.tready(tr),
    .tdata(td),.tstrb(ts),.tkeep(tk),.tlast(tl),.tid('0),.tdest('0),.tuser('0));
  task cyc; @(posedge clk); #1; endtask
  initial begin
    tv=1; cyc; tv=0; cyc; rstn = 1; cyc; cyc;          // TVALID in reset: m+1 (both)
    $display("reset: u m=%0d s=%0d", u.n_err_m, u.n_err_s);
    tv=1; td=1; tl=1; cyc; tv=0; tl=0; cyc;            // good transfer
    tk=4'h3; ts=4'h3; tv=1; cyc; tv=0; cyc;            // good null bytes
    $display("good: u m=%0d s=%0d  n m=%0d s=%0d", u.n_err_m, u.n_err_s, n.n_err_m, n.n_err_s);
    ts=4'h7; tv=1; cyc; tv=0; ts=4'h3; cyc;            // keep_strb: m+1 (both)
    tr=0; tv=1; td=5; cyc; td=6; cyc; tr=1; cyc; tv=0; cyc;  // hold: u m+1; n s+2 (tready low)
    $display("bad: u m=%0d s=%0d  n m=%0d s=%0d (want u 3/0, n 3/2)", u.n_err_m, u.n_err_s, n.n_err_m, n.n_err_s);
    $finish;
  end
endmodule
