module tb;
  logic clk = 0, rstn = 0;
  always #5 clk = ~clk;
  logic awv=0,awr=1,wv=0,wr=1,bv=0,br=1,arv=0,arr=1,rv=0,rr=1;
  logic [1:0] bresp=0, rresp=0;
  axi4l_checker #(.COUNT_ONLY(1)) u(.aclk(clk),.aresetn(rstn),
    .awvalid(awv),.awready(awr),.awaddr('0),.awprot('0),
    .wvalid(wv),.wready(wr),.wdata('0),.wstrb('1),
    .bvalid(bv),.bready(br),.bresp(bresp),
    .arvalid(arv),.arready(arr),.araddr('0),.arprot('0),
    .rvalid(rv),.rready(rr),.rdata('0),.rresp(rresp));
  task cyc; @(posedge clk); #1; endtask
  initial begin
    cyc; cyc; rstn = 1; cyc; cyc;
    awv=1; wv=1; cyc; awv=0; wv=0; bv=1; cyc; bv=0;      // good write
    arv=1; cyc; arv=0; rv=1; cyc; rv=0; cyc;               // good read
    $display("good: m=%0d s=%0d", u.n_err_m, u.n_err_s);
    bv=1; cyc; bv=0; cyc;                                  // B with no write
    arv=1; cyc; arv=0; rv=1; rresp=2'b01; cyc; rv=0; cyc;  // EXOKAY
    $display("bad: m=%0d s=%0d", u.n_err_m, u.n_err_s);
    $finish;
  end
endmodule
