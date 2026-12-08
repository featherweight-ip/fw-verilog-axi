import sys, os
sys.path.insert(0, os.path.abspath("analysis/tests/unit")); sys.path.insert(0, os.path.abspath("analysis/tests"))
from test_kits import _vaxi
from fw.hdl.analysis.patterns import fifo
for m in fifo.match(_vaxi(sys.argv[1], *sys.argv[2:])):
    print(m.params, m.confidence, m.evidence[0]["ref"])
