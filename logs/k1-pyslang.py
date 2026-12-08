import time, pyslang as ps
from pyslang import driver as drv
R='/packets/featherweight-ip/fw-verilog-axi'
H=R+'/env/proto/packages/fw-hdl/src'; P=R+'/packages/fw-proto-axi'
import glob
files=sorted(glob.glob(H+'/*_if.sv'))+[H+'/fw_hdl_pkg.sv',P+'/fw_proto/src/fw_proto_pkg.sv',P+'/src/core/fw_proto_axi4_defs_pkg.sv',P+'/src/core/fw_proto_axi4_core_pkg.sv']
t0=time.time()
d=drv.Driver(); d.addStandardArgs()
args=['slang','-I',H,'-I',P+'/fw_proto/src','-I',P+'/src/core','-Wnone']+files
assert d.parseCommandLine(' '.join(args), drv.CommandLineOptions()); assert d.processOptions()
ok=d.parseAllSources(); t1=time.time()
c=d.createCompilation(); dg=c.getAllDiagnostics(); t2=time.time()
errs=[x for x in dg if x.isError()]
print('parsed',ok,'parse %.2fs elab %.2fs errors %d'%(t1-t0,t2-t1,len(errs)))
print(ps.DiagnosticEngine.reportAll(c.sourceManager,errs[:5])[:2000])

t3=time.time(); out=[]
for tr in d.syntaxTrees:
    def v(n):
        if n.kind==ps.syntax.SyntaxKind.AttributeInstance:
            p=n.parent
            out.append((str(n).strip(), p.kind.name, str(p).strip().split('\n')[0][:70] if p else ''))
        return ps.ast.VisitAction.Advance
    tr.root.visit(v)
print('attr walk %.3fs, %d attrs'%(time.time()-t3,len(out)))
for o in out:
    if 'fw_' in o[0]: print(o)
