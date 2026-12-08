import json, subprocess, glob, os
from collections import Counter
D='analysis/dataset/ips/verilog-axi/records/'
out = subprocess.check_output(['git','status','--short',D]).decode().split('\n')
for line in out:
    if not line.strip(): continue
    f=line.split()[-1]
    new=json.load(open(f)); old=json.loads(subprocess.check_output(['git','show','HEAD:'+f]))
    ca=Counter(m['pattern'] for m in old['matches']); cb=Counter(m['pattern'] for m in new['matches'])
    d={k:(ca[k],cb[k]) for k in set(ca)|set(cb) if ca[k]!=cb[k]}
    fo={k:(len(old[k]) if isinstance(old[k],list) else old[k], len(new[k]) if isinstance(new[k],list) else new[k]) for k in new if k not in ('matches','provenance') and old.get(k)!=new.get(k)}
    print(os.path.basename(f), d, fo)
