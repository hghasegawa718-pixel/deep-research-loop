"""Cooperative research-state writer with prior-byte snapshots and record-ID preservation."""
import argparse, hashlib, json, os, sys, tempfile
from pathlib import Path

TABLES=('questions','sources','claims','actions')
def digest(data): return hashlib.sha256(data).hexdigest()
def load_state(data):
    value=json.loads(data)
    if not isinstance(value,dict): raise ValueError('State must be an object')
    for table in TABLES:
        rows=value.get(table,[])
        if not isinstance(rows,list): raise ValueError(f'{table} must be an array')
        ids=[row.get('id') if isinstance(row,dict) else None for row in rows]
        if any(not isinstance(x,str) or not x for x in ids) or len(ids)!=len(set(ids)):
            raise ValueError(f'{table} requires unique nonempty string IDs')
    return value

def commit(state_path,candidate_path,expected_hash):
    target=Path(state_path).resolve(strict=True)
    candidate=Path(candidate_path).resolve(strict=True)
    if Path(state_path).is_symlink() or target==candidate:
        raise ValueError('Use an ordinary target and a separate proposed file')
    lock=target.with_name(target.name+'.guard-lock')
    lock_fd=None; temporary=None
    try:
        lock_fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        before=target.read_bytes()
        if digest(before)!=expected_hash.lower():
            raise ValueError('State changed since the expected hash; reread disk and reconcile')
        old=load_state(before);after=candidate.read_bytes();new=load_state(after)
        dropped={table:sorted({x['id'] for x in old.get(table,[])}-{x['id'] for x in new.get(table,[])}) for table in TABLES}
        dropped={k:v for k,v in dropped.items() if v}
        if dropped: raise ValueError('Proposed state drops existing IDs: '+json.dumps(dropped))
        # Keep a content-addressed pre-write snapshot. Existing bytes must agree.
        history=target.with_name(target.name+'.history')
        history.mkdir(exist_ok=True)
        backup=history/(digest(before)+'.json')
        try:
            with backup.open('xb') as handle:
                handle.write(before);handle.flush();os.fsync(handle.fileno())
        except FileExistsError:
            if backup.read_bytes()!=before: raise ValueError('History identity collision')
        fd,name=tempfile.mkstemp(prefix=target.name+'.',suffix='.proposed',dir=target.parent)
        temporary=Path(name)
        with os.fdopen(fd,'wb') as handle:
            handle.write(after);handle.flush();os.fsync(handle.fileno())
        # Cooperative locking only: detect a changed noncooperating writer before replace.
        if target.read_bytes()!=before: raise ValueError('Target changed during commit; reconcile first')
        os.replace(temporary,target);temporary=None
        actual=target.read_bytes()
        if actual!=after: raise ValueError('Post-write bytes differ; inspect disk and history')
        return {'before_sha256':digest(before),'after_sha256':digest(actual),'bytes':len(actual),'snapshot':str(backup),'scope':'Cooperating writers only; no remote-content or semantic validation'}
    finally:
        if temporary is not None: temporary.unlink(missing_ok=True)
        if lock_fd is not None:
            os.close(lock_fd);lock.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('state');p.add_argument('proposed');p.add_argument('--expected-sha256',required=True)
    args=p.parse_args()
    try:
        print(json.dumps(commit(args.state,args.proposed,args.expected_sha256),ensure_ascii=False))
    except (ValueError,OSError) as exc:
        print(json.dumps({'saved':False,'reason':str(exc)},ensure_ascii=False));return 1
    return 0
if __name__=='__main__': sys.exit(main())
