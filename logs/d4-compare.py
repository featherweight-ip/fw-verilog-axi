# D4: compare verilog-axi dataset records before kits (fw-hdl a165d17) with HEAD.
# Run from packages/fw-hdl: python3 ../../logs/d4-compare.py [variant]
import json, subprocess, sys, os
from collections import Counter
BEFORE = 'a165d17'; D = 'analysis/dataset/ips/verilog-axi/records/'
var = sys.argv[1] if len(sys.argv) > 1 else 'baseline'
names = subprocess.check_output(['git','ls-tree','--name-only',BEFORE,D]).decode().split()
def pats(r): return Counter(m['pattern'] for m in r['matches'])
def tie(r):
    # largest group of findings sharing the worst slack (timing attribution ties)
    c = Counter(f.get('worst_slack_ps') for f in r['findings'] if f['kind']=='recurrence_on_critical_path')
    return max(c.values()) if c else 0
for f in names:
    if not f.endswith('@%s.json' % var): continue
    old = json.loads(subprocess.check_output(['git','show','%s:%s' % (BEFORE,f)]))
    new = json.load(open(f))
    po, pn = pats(old), pats(new)
    d = {k:(po[k],pn[k]) for k in sorted(set(po)|set(pn)) if po[k]!=pn[k]}
    print(os.path.basename(f).split('@')[0])
    print('  boundaries', old['boundaries'], '->', new['boundaries'])
    print('  recurrence', po['recurrence'], '->', pn['recurrence'], ' worst-slack tie', tie(old), '->', tie(new))
    print('  changed', d)
