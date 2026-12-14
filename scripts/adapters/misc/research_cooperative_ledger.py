"""Task-side canonical write gate using the frozen Skill's existing checker/writer.

No research or model execution. This does not intercept callers bypassing the gate.
"""
import sys as _sys
from pathlib import Path as _Path
_ROOT = _Path(__file__).resolve().parent
while _ROOT.name != "scripts" and _ROOT.parent != _ROOT:
    _ROOT = _ROOT.parent
_SKILL_ROOT = _ROOT.parent
for _p in [_ROOT] + [q for q in _ROOT.rglob("*") if q.is_dir()]:
    _s = str(_p)
    if _s not in _sys.path:
        _sys.path.insert(0, _s)
import _paths


from pathlib import Path
import argparse,hashlib,importlib.util,json,subprocess,sys
H=lambda b:hashlib.sha256(b).hexdigest()
def run(workspace,frozen,manifest,state,proposal,expected):
 root=Path(workspace).resolve(strict=True);F=Path(frozen).resolve(strict=True)
 m=json.loads(Path(manifest).read_text(encoding='utf-8-sig'))
 for name,h in m['files'].items():
  p=(F/name).resolve(strict=True)
  if not p.is_relative_to(F) or H(p.read_bytes())!=h:raise ValueError('Frozen Skill source identity mismatch')
 def local(p):
  q=Path(p);out=q.resolve(strict=True)
  if q.is_symlink() or not out.is_relative_to(root):raise ValueError('Explicit ordinary task file required')
  return out
 target,candidate=local(state),local(proposal)
 if target==candidate:raise ValueError('Separate proposal required')
 before=target.read_bytes()
 if H(before)!=expected:raise ValueError('Canonical changed; reread and reconcile without automatic retry')
 proposed=candidate.read_bytes()
 if len(proposed)>8*1024*1024:raise ValueError('Proposal too large')
 # Validate proposed canonical namespaces and references before any target mutation.
 checked=subprocess.run([sys.executable,'-X','utf8',str(F/'scripts/research_ledger.py'),'check',str(candidate),'--process'],capture_output=True,text=True,encoding='utf8')
 if checked.returncode:raise ValueError('Proposed canonical fails frozen ledger check; target unchanged')
 check=json.loads(checked.stdout)
 if check.get('mechanical_pass') is not True:raise ValueError('Frozen mechanical check not affirmative')
 spec=importlib.util.spec_from_file_location('pinned_state_writer',F/'scripts/research_state.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 receipt=module.commit(target,candidate,expected)
 assert Path(receipt['snapshot']).read_bytes()==before
 assert target.read_bytes()==proposed
 return {'saved':True,**receipt,'proposal_sha256':H(proposed),'source_writer_sha256':H((F/'scripts/research_state.py').read_bytes()),'mechanical_check':check,'scope':'Cooperating task-side writes with prior bytes; no semantic approval, adversarial filesystem atomicity or bypass prevention'}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['workspace','frozen','manifest','state','proposal','expected-sha256']:p.add_argument('--'+key,required=True)
 a=p.parse_args()
 try:r=run(a.workspace,a.frozen,a.manifest,a.state,a.proposal,a.expected_sha256)
 except (ValueError,OSError,AssertionError) as e:print(json.dumps({'saved':False,'reason':str(e)},ensure_ascii=False));return 1
 print(json.dumps(r,ensure_ascii=False));return 0
if __name__=='__main__':sys.exit(main())
