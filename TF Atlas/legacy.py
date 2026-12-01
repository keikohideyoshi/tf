from collections import deque
from heapq import heappush, heappop
from model import W,H

class Cancelled(Exception): pass

def plan(world,start,end,limit,wanted,avoided,sea=False,unknown=False,strict=False,flight=0,cancel=lambda:False):
    blocked={15}|(set() if sea else {1})|(set() if unknown else {0})
    def matches(a,b,keys): return (a,b) in keys or (a,None) in keys
    rewards={}; risks={}
    for i,objs in world.objects.items():
        r=frozenset((i,a,b) for a,b,n in objs if matches(a,b,wanted))
        v=frozenset((i,a,b) for a,b,n in objs if matches(a,b,avoided))
        if r: rewards[i]=r
        if v: risks[i]=v
    def valid(i): return world.terrain[i] not in blocked and not(strict and i in risks)
    def neighbors(i):
        x,y=divmod(i,H)
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                if (dx or dy) and 0<=x+dx<W and 0<=y+dy<H:
                    j=(x+dx)*H+y+dy
                    if valid(j): yield j
    if not valid(start) or (end is not None and not valid(end)): return []
    def check():
        if cancel(): raise Cancelled()
    from functools import lru_cache
    @lru_cache(None)
    def flights(i):
        x,y=divmod(i,H); out=[]
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                if not (dx or dy): continue
                for d in range(1,flight+1):
                    u,w=x+dx*d,y+dy*d
                    if not (0<=u<W and 0<=w<H): break
                    j=u*H+w
                    if world.terrain[j]==15: break
                    if valid(j): out.append(j)
        return tuple(out)
    # Exact reverse distances, bounded by the step budget.
    dist={}
    if end is not None:
        dist[end,True]=dist[end,False]=0; q=deque([(end,True),(end,False)])
        while q:
            check(); i,used=q.popleft(); d=dist[i,used]
            edges=[((j,used),1) for j in neighbors(i)] if d<limit else []
            if used: edges.extend(((j,False),0) for j in flights(i))
            for key,cost in edges:
                nd=d+cost
                if nd<dist.get(key,limit+1):
                    dist[key]=nd
                    (q.append if cost else q.appendleft)(key)
        if (start,False) not in dist: return []
    empty=frozenset()
    def stats(path):
        r=set(); v=set()
        for i in path: r.update(rewards.get(i,())); v.update(risks.get(i,()))
        return len(r),len(v)
    def score(path,mode,f=-1):
        r,v=stats(path); n=len(path)-1-(f>=0)
        return (r-v,r,-v,-n,-(f>=0)) if mode==0 else (-v,r,-n,-(f>=0))
    results=[]
    if end is not None:
        path=[start]; used=False; f=-1
        while path[-1]!=end:
            i=path[-1]; d=dist[i,used]
            opts=[(j,used) for j in neighbors(i) if dist.get((j,used),limit+1)==d-1]
            if not used: opts.extend((j,True) for j in flights(i) if dist.get((j,True),limit+1)==d)
            j,u=min(opts,key=lambda t:(len(risks.get(t[0],())), -len(rewards.get(t[0],())),t[1]!=used))
            if u!=used: f=len(path)
            path.append(j); used=u
        results.append(('Legkevesebb gyalogos lépés',path,f))
    alternatives={}
    import math
    def sector(j):
        x,y=divmod(start,H); u,w=divmod(j,H)
        return round(math.atan2(w-y,u-x)*4/math.pi)%8
    for mode,name in [(0,'Objektumoptimalizált'),(1,'Elkerülésre optimalizált')]:
        best,bf=(results[0][1],results[0][2]) if results else ([start],-1)
        bestscore=score(best,mode,bf)
        beam=[((start,),rewards.get(start,empty),risks.get(start,empty),-1)]
        for depth in range(1,limit+2 if flight else limit+1):
            check(); candidates={}
            for path,r,v,f in beam:
                used=f>=0; walked=len(path)-1-used
                edges=[(j,f) for j in neighbors(path[-1])] if walked<limit else []
                if not used: edges.extend((j,len(path)) for j in flights(path[-1]))
                for j,nf in edges:
                    nu=nf>=0; nw=depth-nu
                    if end is not None and dist.get((j,nu),limit+1)>limit-nw: continue
                    nr=r|rewards.get(j,empty); nv=v|risks.get(j,empty); np=path+(j,)
                    key=(j,nr,nv,nu)
                    if key in candidates: continue
                    candidates[key]=(np,nr,nv,nf)
                    if end is None or j==end:
                        sc=(len(nr)-len(nv),len(nr),-len(nv),-nw,-nu) if mode==0 else (-len(nv),len(nr),-nw,-nu)
                        if end is None and nr-rewards.get(start,empty):
                            sec=sector(j); alt=(len(nr)-len(nv),len(nr),-len(nv),-nw,-nu)
                            if sec not in alternatives or alt>alternatives[sec][0]: alternatives[sec]=(alt,np,nf)
                        if sc>bestscore: best,bf,bestscore=list(np),nf,sc
            if not candidates: break
            def rank(t):
                p,r,v,f=t; d=dist.get((p[-1],f>=0),0)
                return (len(r)-len(v),len(r),-len(v),-d) if mode==0 else (-len(v),len(r),-d)
            ranked=sorted(candidates.values(),key=rank,reverse=True); buckets={}
            for t in ranked:
                key=(sector(t[0][-1]) if end is None else 0,t[3]>=0)
                bucket=buckets.setdefault(key,[])
                if len(bucket)<(80 if end is None else 160): bucket.append(t)
            beam=[t for bucket in buckets.values() for t in bucket]
        results.append((name,best,bf))
    if end is None:
        pool=[(p,f) for _,p,f in results]+[(list(p),f) for _,p,f in alternatives.values()]; chosen=[]
        for p,f in sorted(pool,key=lambda t:score(t[0],0,t[1]),reverse=True):
            cells=set(p[1:]); r,v=stats(p)
            if chosen and (r<=stats([start])[0] or any(len(cells & set(q[1:]))/max(1,len(cells | set(q[1:])))>=.65 for q,_ in chosen)): continue
            chosen.append((p,f))
            if len(chosen)==5: break
        results=[(f'{i+1}. útvonal',p,f) for i,(p,f) in enumerate(chosen)]
    return [(name,path,*stats(path),f) for name,path,f in results]
