# K5c: kit channels per verilog-axi top (default params), all rtl/*.v loaded; run from packages/fw-hdl under direnv
import yaml, glob
from collections import Counter
from pathlib import Path
from fw.hdl.analysis.frontend.load import load
from fw.hdl.analysis.model import build_design
from fw.hdl.analysis.rank.boundaries import kit_boundaries
V = Path("packages/verilog-axi/rtl")
tops = sorted({t["top"] for t in yaml.safe_load(open("analysis/dataset/ips/verilog-axi/ip.yaml"))["tops"]})
for t in tops:
    try:
        d = build_design(load(sorted(V.glob("*.v")), top=t))
    except Exception as e:
        print(t, "ERR", str(e)[:80]); continue
    print(f"{t:22s}", dict(Counter(b.kit["kit"] for b in kit_boundaries(d))))
