"""Fail closed on malformed answers; compare discrete values without tolerances."""
import json,os,stat,sys
from pathlib import Path

def object_once(items):
    out={}
    for k,v in items:
        if k.strip() in out:raise ValueError('repeated key')
        out[k.strip()]=v
        if k.strip()!=k:raise ValueError('noncanonical key')
    return out

def grade(p):
    target=json.loads((Path(__file__).with_name('gt.json')).read_text())
    try:
        fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb')as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError()
            b=f.read(8193)
        if not 0<len(b)<=8192:raise ValueError()
        answer=json.loads(b.decode('utf-8'),object_pairs_hook=object_once)
        if type(answer)!=dict or set(answer)!=set(target['fields']):raise ValueError()
        details={}
        for k,s in target['fields'].items():
            got=answer[k];want=s['value']
            if type(got)!=list:raise ValueError()
            if any(type(n)!=int or not s['lo']<=n<=s['hi'] or n in s.get('exclude',[]) for n in got):raise ValueError()
            if s.get('unique',True) and len(got)!=len(set(got)):raise ValueError()
            if 'size'in s and len(got)!=s['size']:raise ValueError()
            if s['mode']=='set':
                hit=set(got)==set(want)
                details[k]=dict(ok=hit,miss=sorted(set(want)-set(got)),extra=sorted(set(got)-set(want)),correct=len(set(got)&set(want)))
            elif s['mode']=='sequence':
                details[k]=dict(ok=got==want,wrong=[i+1 for i in range(len(want))if i>=len(got)or got[i]!=want[i]])
            else:raise RuntimeError('bad verifier configuration')
        return dict(valid=True,score=int(all(v['ok']for v in details.values())),details=details)
    except (KeyError,ValueError,OSError,UnicodeError,TypeError,RecursionError,OverflowError):
        return dict(valid=False,score=0)
if __name__=='__main__':
    a,r,d=map(Path,sys.argv[1:])
    result=grade(a)
    r.write_text(str(result['score'])+'\n')
    d.write_text(json.dumps(result,indent=2)+'\n')
