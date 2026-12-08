import json, sys, os
sys.path.insert(0, os.path.abspath("analysis/tests/unit")); sys.path.insert(0, os.path.abspath("analysis/tests"))
from test_kits import _vaxi
from fw.hdl.analysis.emit.report import build_report, dumps
from fw.hdl.analysis.patterns.handshake_register import _kit_channels
top = sys.argv[1]; files = sys.argv[2:]
d = _vaxi(top, *files)
for p in d.instances:
    for v, (lab, pay) in _kit_channels(d, p).items():
        print("CH", p, v, lab, sorted(pay)[:4])
rep = json.loads(dumps(build_report(d)))
for m in rep["matches"]:
    if m["key"].split(":")[0] in ("fixed_delay", "cdc_channel"):
        print(json.dumps({k: m.get(k) for k in ("key","params","rank","group","score","labels")}))
