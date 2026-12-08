#!/bin/bash
# Runs fw-proto-axi dfm suites in the proto env, one after another, -j 1
# (parallel verilator C++ builds get OOM-killed here). For each suite S:
# logs/a0-fw-proto-axi-S.log and logs/a0-fw-proto-axi-S.rc (exit code).
# Usage (detached): setsid nohup env/proto/run-baselines.sh ip fv-prove >/dev/null 2>&1 &
ROOT=/packets/featherweight-ip/fw-verilog-axi
cd $ROOT/packages/fw-proto-axi || exit 1
for s in "$@"; do
  rm -f $ROOT/logs/a0-fw-proto-axi-$s.rc
  direnv exec $ROOT/env/proto dfm run -j 1 $s > $ROOT/logs/a0-fw-proto-axi-$s.log 2>&1
  echo $? > $ROOT/logs/a0-fw-proto-axi-$s.rc
  ls -td rundir/out/*/ | head -1 >> $ROOT/logs/a0-fw-proto-axi-$s.rc
done
