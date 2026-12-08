import json, sys, os
sys.path.insert(0, os.path.abspath("analysis/tests/unit")); sys.path.insert(0, os.path.abspath("analysis/tests"))
from test_kits import _vaxi
from fw.hdl.analysis.patterns import mmio_regfile
top = sys.argv[1]; files = sys.argv[2:]
d = _vaxi(top, *files)
for m in mmio_regfile.match(d):
    print(m.instances, {k: v for k, v in m.params.items()}, m.evidence)
# composed-guards: K6C_CG=1
if os.environ.get("K6C_CG"):
    from fw.hdl.analysis.model.variants import apply
    apply([b for p in d.instances for b in d.blocks_of(p)], "composed-guards")
    for m in mmio_regfile.match(d):
        print("CG", m.instances, m.params["address"], m.params["data"], m.params["count"], m.params["read_mux"])
