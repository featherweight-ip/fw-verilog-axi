import json, sys
import os; sys.path.insert(0, os.path.abspath("analysis/tests/unit")); sys.path.insert(0, os.path.abspath("analysis/tests"))
from test_kits import _vaxi
from fw.hdl.analysis.emit.report import build_report, dumps
top = sys.argv[1]; files = sys.argv[2:]
rep = json.loads(dumps(build_report(_vaxi(top, *files))))
from collections import Counter
print(Counter(m["key"].split(":")[0] for m in rep["matches"]))
for m in rep["matches"]:
    if m["key"].split(":")[0] in ("handshake_register","skid_buffer","fifo"):
        print(m["key"], m.get("params",{}).get("d_out"), m.get("confidence"))
if len(sys.argv) > 1 and os.environ.get("ONE"):
    print(json.dumps([m for m in rep["matches"] if m["key"].startswith("handshake_register")][:2], indent=1))
