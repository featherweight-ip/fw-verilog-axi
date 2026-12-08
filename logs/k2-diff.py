import json, subprocess, glob, os
from collections import Counter
D='analysis/dataset/ips/verilog-axi/records/'
def flat(o,p=''):
    if isinstance(o,dict):
        r={}
        for k,v in o.items(): r.update(flat(v,f'{p}.{k}'))
        return r
    return {p:o}
for f in sorted(glob.glob(D+'*@composed-guards.json')):
    new=json.load(open(f)); old=json.loads(subprocess.check_output(['git','show','HEAD:'+f]))
    a,b=flat(old),flat(new)
    ch=[k for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k) and 'provenance' not in k and 'time' not in k.lower()]
    print(os.path.basename(f), {k:(a.get(k) if not isinstance(a.get(k),list) else len(a.get(k)), b.get(k) if not isinstance(b.get(k),list) else len(b.get(k))) for k in ch})
