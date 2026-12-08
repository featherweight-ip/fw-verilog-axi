# K4: AXI4 buses / rv channels recognized per verilog-axi top (baseline), from the survey report.
# Run from packages/fw-hdl: python ../../logs/k4-buses.py
import fw.hdl.analysis.dataset as ds
rows = []
def rec(ip, t, variant, report, design):
    bs = [b for b in report["boundaries"] if b.get("kit")]
    buses = {}
    for b in bs:
        if b["kit"]["kit"] == "axi4":
            buses.setdefault(b["kit"]["bus"], [b["kit"]["role"], []])[1].append(b["kit"]["channel"])
    rv = [b["kit"]["channel"] for b in bs if b["kit"]["kit"] == "rv"]
    rows.append((ds.entry_name(t), {k: f"{r}:{''.join(c)}" for k, (r, c) in sorted(buses.items())}, rv))
    return {}
ds.build_record = rec
ds.validate = lambda *a: None
import fw.hdl.analysis.schemas as sc; sc.validate = lambda *a: None
import pathlib, tempfile
ds.run("analysis/dataset/ips/verilog-axi/ip.yaml", dataset=tempfile.mkdtemp())
for n, b, rv in rows:
    print(f"{n:28s} axi4={b} rv={len(rv)} {[c for c in rv if 'axi' in c]}")
