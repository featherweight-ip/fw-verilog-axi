#!/bin/bash
# D3: reference reports for more verilog-axi tops. Usage: run.sh <name> <top> [gparams]
N=$1; T=$2; G=$3
R=/packets/featherweight-ip/fw-verilog-axi
O=$R/logs/d3/out/$N
cd $R && direnv exec . bash -c "AXI_RTL=\$IVPM_PACKAGES/verilog-axi/rtl GPARAMS='$G' /usr/bin/timeout 550 packages/fw-hdl/analysis/flows/verilog_axi/ref_reports.sh $T $O" > $R/logs/d3/$N.log 2>&1
echo "$N rc=$?"
