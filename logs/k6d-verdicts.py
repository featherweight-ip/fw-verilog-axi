import sys
from fw.hdl.analysis.dataset import load_records, load_triage, verdict, entry_name
ds="analysis/dataset"; tr=load_triage(ds)
pats=sys.argv[1:]
for r in load_records(ds):
    if r["ip"]!="verilog-axi": continue
    for m in r["matches"]:
        if m["pattern"] in pats or "*" in pats:
            e=verdict(tr["verilog-axi"],m["key"],r["top"],entry_name(r))
            print(f'{entry_name(r)}@{r["variant"]}\t{m["key"]}\t{e["verdict"] if e else "-"}')
