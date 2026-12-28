"""Native records, calibration naming and independent digital transitions. No solving."""
from pathlib import Path
from PIL import Image
import duckdb,json,hashlib,io,sys,tempfile,collections,urllib.request,os
root=Path(__file__).resolve().parent
revision="d71ba52761e497b18bbe5743efcbafb0d1f21091"
homepage="https://huggingface.co/datasets/felixfabricius/robot-chess-commentator-squares"
source=root/'source'
obj={s+".parquet":"data/boards/"+s+"-00000-of-00001.parquet" for s in ("train","test","val")}
obj.update({'squares.md':'README.md','calibration.json':'calibration.json'})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files():
 for local,fn in obj.items():
    p=source/local
    url=homepage+'/resolve/'+revision+'/'+fn
    if not p.exists() and '--fetch' in sys.argv:
        source.mkdir(exist_ok=True)
        urllib.request.urlretrieve(url,str(p)+'.download')
        os.replace(str(p)+'.download',p)
    yield local,dict(url=url,sha256=sha(p))
alphabet='.KQRBNPkqrbnp'
squares=[f+r for f in 'abcdefgh' for r in '12345678']
def key(s):return 8*(int(s[1])-1)+'abcdefgh'.index(s[0])+1
def decode(fen):
 rows=fen.split()[0].split('/')
 assert len(rows)==8
 a={}
 for y,row in enumerate(rows):
    z=''.join('.'*int(x)if x.isdigit()else x for x in row)
    assert len(z)==8 and set(z)<=set(alphabet)
    for x,b in enumerate(z):a[chr(97+x)+str(8-y)]=b
 return a
def moveverify(before,after,move):
 x,y=move[:2],move[2:]
 q=decode(before);target=decode(after)
 assert before.split()[1]=='b'and after.split()[1]=='w'and q[y]=='.'
 i,j=ord(y[0])-ord(x[0]),int(y[1])-int(x[1])
 assert (q[x]=='r' and j==0 and i==2 and q['g8']=='.')or(q[x]=='b' and i==-1 and j==-1)
 q[x],q[y]='.',q[x]
 assert q==target
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def raw():
 q=duckdb.connect(config={'autoinstall_known_extensions':False,'threads':2})
 fn=str(source/'*.parquet').replace("'","''")
 q.sql(f"create view boards as select * from read_parquet('{fn}',filename=true)")
 return q
def scan(q):
 stats=collections.Counter()
 err={}
 for idx,s,l,f,same,play,m in q.sql("select image_id,setup_id,labels,board_fen,fen_matches_pixels,valid_game_position,move_uci from boards order by image_id").fetchall():
    a=decode(f)
    di={k:[a[k],alphabet[v]]for k,v in zip(squares,l,strict=True)if a[k]!=alphabet[v]}
    assert same==bool(not di)
    if di:err[idx]={'setup':s,'recorded_move':m,'valid_game_position':play,'diff':di}
    stats['boards']+=1;stats['errors']+=bool(di);stats['squares']+=len(di)
    stats['moves']+=bool(m);stats['valid_game_errors']+=play and bool(di)
    stats['with_move_errors']+=bool(m) and bool(di);stats['valid_game']+=play
 return dict(counts=dict(stats),cases=err)
slots=dict(a1=132,a2=133,b1=359,b2=360)
def build(d):
 report=dict(source=homepage,revision=revision,files=dict(files()),credit="Felix Fabricius, 2026, Robot chess commentator, boards configuration. CC BY 4.0. Files re-encoded as lossless RGB PNGs without metadata. Task concept and square comparison added here.",license="https://creativecommons.org/licenses/by/4.0/",records={})
 q=raw()
 survey=scan(q)
 assert survey['counts']['boards']==371 and survey['counts']['squares']==52
 save(d/'survey.json',survey)
 print(survey['counts'])
 folder=d/'episode/public/assets';folder.mkdir(parents=True,exist_ok=True)
 layouts={}
 cal=json.loads((source/'calibration.json').read_text())
 for pic,which in slots.items():
    sid,idx,n,l,fen,prev,m,v,z,b,split=q.sql("select setup_id,image_id,top_left_corner,labels,board_fen,previous_board_fen,move_uci,valid_game_position,fen_matches_pixels,warped_image.bytes,filename from boards where image_id='board_%03d'"%which).fetchone()
    assert v and z
    moveverify(prev,fen,m)
    a=decode(fen);assert a=={s:alphabet[j]for s,j in zip(squares,l,strict=True)}
    assert layouts.setdefault(pic[0],a)==a
    proj=cal[sid]['camera_natural_orientation']['order']
    assert proj['tl']==['a8','a1','h1','h8'][n]
    p=folder/(pic+'.png')
    im=Image.open(io.BytesIO(b)).convert('RGB')
    Image.frombytes('RGB',im.size,im.tobytes()).save(p)
    report['records'][pic]=dict(board=idx,setup=sid,split=Path(split).name,recorded_corner=n,view=proj,fen=fen,previous=prev,move=m,native_hash=hashlib.sha256(b).hexdigest(),public_hash=sha(p))
 save(d/'origin.json',report)
 a,b=layouts['a'],layouts['b']
 plan={}
 for s in squares:
    p,q=a[s],b[s]
    plan[s]=[p,q,'clear' if p=='.'or q=='.'else 'keep' if p==q else 'change_side' if p.islower()!=q.islower()else 'change_shape']
 keep=sorted(key(k) for k,v in plan.items()if v[-1]=='keep')
 save(d/'join.json',plan)
 save(d/'episode/gt.json',dict(fields=dict(keep=dict(mode='set',lo=1,hi=64,value=keep))))
 print(dict(keep=keep))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description="Rebuild the two photo pairs and GT, in a disposable directory.")
    parser.add_argument('--cache',type=Path,help='Local directory containing the five pinned source files')
    parser.add_argument('--fetch',action='store_true',help='Allow downloading missing source files for this audit')
    args=parser.parse_args()
    if not args.cache and not args.fetch:
        parser.error('Give --cache PATH for an offline audit or --fetch to allow public downloads.')
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        source=args.cache.resolve() if args.cache else d/'cache'
        expected=json.loads((root/'origin.json').read_text())
        assert dict(files())==expected['files']
        out=d/'generated'
        out.mkdir()
        build(out)
        refs={k:root/k for k in ('origin.json','survey.json','join.json')}
        refs['episode/gt.json']=root.parent/'tests/gt.json'
        for name in slots:
            refs['episode/public/assets/'+name+'.png']=root.parent/'environment/assets'/(name+'.png')
        for name,ref in refs.items():
            p=out/name
            if p.suffix=='.png':
                with Image.open(p) as img, Image.open(ref) as final:
                    assert img.mode==final.mode and img.size==final.size and img.tobytes()==final.tobytes()
                print(name,'pixels match', 'same encoding' if sha(p)==sha(ref) else 'encoder differs')
            else:
                a=json.loads(p.read_text())
                b=json.loads(ref.read_text())
                if name=='origin.json':
                    # zlib versions may produce different PNG bytes. Check each local
                    # air-gapped input against its recorded hash and compare pixels above.
                    for slot in slots:
                        file=root.parent/'environment/assets'/(slot+'.png')
                        assert b['records'][slot].pop('public_hash')==sha(file)
                        a['records'][slot].pop('public_hash')
                assert a==b,name
                print(name,'verified')
