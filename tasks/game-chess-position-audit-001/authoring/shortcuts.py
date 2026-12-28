"""Privileged baselines. Offline. This file is never part of the agent input."""
from pathlib import Path
from collections import Counter
from itertools import product
import json
import cv2
import numpy as np

root=Path(__file__).resolve().parent
t=json.loads((root/'join.json').read_text())
observations=json.loads((root/'centers.json').read_text())
images={k:cv2.imread(str(root.parent/'environment/assets'/(k+'.png'))) for k in observations}
names='abcdefgh'
board={'a1':(6,171),'a2':(108,173),'b1':(114,212),'b2':(59,181)}


def cell(s):
    return names.index(s[0]),int(s[1])-1


def center(k,s):
    f,r=cell(s)
    i,j={'a1':(7-r,7-f),'a2':(7-f,r),'b1':(7-r,7-f),'b2':(f,7-r)}[k]
    a,b=board[k]
    return a+25+50*i,b+25+50*j


def tile(k,s,w,h,src):
    x,y=center(k,s) if src=='lattice' else observations[k][s]
    frame=cv2.copyMakeBorder(images[k],200,200,200,200,cv2.BORDER_REPLICATE)
    return frame[200+y+18-h:200+y+18,200+x-w//2:200+x+w//2]


def compare(u,v,method):
    if method=='hist':
        def hist(z):
            d=cv2.calcHist([cv2.cvtColor(z,cv2.COLOR_BGR2HSV)],[0,1,2],None,[12,6,8],[0,180,0,256,0,256])
            return d/d.sum()
        return float(np.minimum(hist(u),hist(v)).sum())
    if method=='rgb':
        return -float(np.mean(np.abs(u.astype(float)-v)))
    if method=='mean':
        return -float(np.linalg.norm(u.mean(axis=(0,1))-v.mean(axis=(0,1))))
    def normal(im):
        a=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(float)
        if method=='edge':
            a=np.hypot(*np.gradient(a))
        a-=a.mean()
        return a/max(np.linalg.norm(a),1e-12)
    return float((normal(u)*normal(v)).sum())


def run():
    # Deliberately give the heuristics both side agreement and target size.
    possible=[s for s,v in t.items() if v[-1] in ('keep','change_shape')]
    keep={s for s in possible if t[s][-1]=='keep'}
    seen=[s for s,v in t.items() if v[-1]!='clear']
    location={}
    windows={}
    def hits(keys,score):
        return len(keep.intersection(keys[n] for n in np.argsort(-np.array(score))[:len(keep)]))
    for label,cells in [('all',list(t)),('occupied',seen),('same_side',possible)]:
        xy=np.array([cell(s) for s in cells],float)
        x,y=xy.T
        d=np.abs(xy-3.5)
        weights=[x,y,x+y,x-y,x+8*y,8*x+y,d.sum(1),d.max(1),d.min(1),(d*d).sum(1)]
        for i,w in enumerate(weights):
            for sign in [-1,1]:
                location[f'{label}_{i}_{sign}']=hits(cells,sign*w)
    for src,(w,h),metric in product(('click','lattice'),((32,32),(46,46),(40,80),(60,120),(78,152)),
                                    ('hist','rgb','mean','ncc','edge')):
        crops={k:{s:tile(k,s,w,h,src) for s in possible} for k in images}
        matrix=np.array([[compare(crops[a][s],crops[b][s],metric) for s in possible]
                         for a,b in product(('a1','a2'),('b1','b2'))])
        for pool,z in [('axis',matrix[0]),('average',matrix.mean(0)),('best',matrix.max(0))]:
            windows[f'{src}_{w}x{h}_{metric}_{pool}']=hits(possible,z)
    return dict(shared=len(seen),same_side=len(possible),target=len(keep),
                location_histogram=dict(Counter(location.values())),
                crop_histogram=dict(Counter(windows.values())),location=location,crops=windows)


if __name__=='__main__':
    cv2.setNumThreads(1)
    print(json.dumps(run(),indent=2))
