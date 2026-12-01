"""Object-directed anytime search. Each worker retains its best feasible routes."""
import time, math, os, multiprocessing as mp, queue, random
from collections import deque
from functools import lru_cache
from model import W,H
from teleport import zone
from legacy import Cancelled

class Search:
 def __init__(self,world,start,limit,wanted,avoided,sea,unknown,strict,flight,teleports):
  self.world=world; self.start=start; self.limit=limit; self.flight=flight; self.tp=teleports
  self.R={}; self.V={}; self.empty=frozenset(); self.block={15}|({1} if not sea else set())|({0} if not unknown else set()); self.strict=strict
  for i,objs in world.objects.items():
   for keys,d in ((wanted,self.R),(avoided,self.V)):
    v=frozenset((i,a,b) for a,b,n in objs if (a,b) in keys or (a,None) in keys)
    if v:d[i]=v
  self.targets=tuple(self.R)
  self.zones={}
  for j in self.targets:self.zones.setdefault(zone(j),[]).append(j)
 def land(self,i):return self.world.terrain[i]!=15 and not(self.strict and i in self.V)
 def walk(self,i):return self.land(i) and self.world.terrain[i] not in self.block
 @lru_cache(maxsize=16000)
 def neighbors(self,i,flight=False):
  x,y=divmod(i,H); out=[]
  for dx in (-1,0,1):
   for dy in (-1,0,1):
    if not(dx or dy):continue
    for d in range(1,(self.flight if flight else 1)+1):
     u,v=x+dx*d,y+dy*d
     if not(0<=u<W and 0<=v<H):break
     j=u*H+v
     if self.world.terrain[j]==15:break
     if self.walk(j):out.append(j)
  return tuple(out)
 @lru_cache(maxsize=4096)
 def jumps(self,i,k):
  _,rad,cross=self.tp[k]; x,y=divmod(i,H); z=zone(i)
  return tuple(j for j in (self.targets if cross else self.zones.get(z,()) if z is not None else ()) if j!=i and self.land(j) and (j//H-x)**2+(j%H-y)**2<=rad*rad)
 def initial(self):return ((self.start,),(),self.R.get(self.start,self.empty),self.V.get(self.start,self.empty),0,0,0,0)
 def add(self,s,j,k):
  p,m,r,v,w,f,a,b=s
  return (p+(j,),m+(k,),r|self.R.get(j,self.empty),v|self.V.get(j,self.empty),w+(k=='walk'),f+(k=='flight'),a+(k=='tiltott'),b+(k=='tudat'))
 @staticmethod
 def score(s):return (len(s[2]),-len(s[3]),-s[4],-s[6]-s[7],-s[5])
 @lru_cache(maxsize=2500)
 def walking_targets(self,i,remaining):
  # Shortest legal walking path to every reward within the remaining budget.
  q=deque([(i,())]); seen={i}; out=[]
  while q:
   j,p=q.popleft()
   if len(p)>=remaining:continue
   for n in self.neighbors(j):
    if n in seen:continue
    seen.add(n); np=p+(n,); q.append((n,np))
    if n in self.R:out.append(np)
  return tuple(out)
 def edges(self,s,caps,style,rng):
  p,m,r,v,w,f,a,b=s;i=p[-1]; rem=self.limit-w
  if rem:
   for path in self.walking_targets(i,rem):
    if not self.R[path[-1]]-r:continue
    ns=s
    for j in path:ns=self.add(ns,j,'walk')
    yield ns
  if self.flight and not f:
   for j in self.neighbors(i,True):yield self.add(s,j,'flight')
  for k,n in enumerate((a,b)):
   if n>=caps[k]:continue
   js=self.jumps(i,k); kind=('tiltott','tudat')[k]
   # All direct reward destinations are considered, including sparse regions.
   for j in js:
    if self.R[j]-r:yield self.add(s,j,kind)
 def run(self,seconds,style,emit,stop):
  if not self.land(self.start):return
  deadline=time.monotonic()+seconds; rng=random.Random(style+31); initial=self.initial(); best={}; seeds=[initial]; last=0
  def record(s):
   i=s[0][-1]; key=(i//H//5,i%H//5,s[6],s[7]); old=best.get(key)
   if old is None or self.score(s)>self.score(old):best[key]=s
  def publish():
   emit(sorted(best.values(),key=self.score,reverse=True)[:40])
  record(initial)
  a,b=(t[0] for t in self.tp); stages=[(0,0)] + sorted(((x,y) for x in range(a+1) for y in range(b+1) if x or y),key=lambda t:(sum(t),t[style%2]))
  width=(40,100,180)[style%3]; stage_time=seconds/max(1,len(stages))
  for si,caps in enumerate(stages):
   if stop() or time.monotonic()>=deadline:break
   cutoff=min(deadline,time.monotonic()+stage_time*(1.4 if si==len(stages)-1 else 1))
   beam=[initial]+[s for s in seeds if s[6]<=caps[0] and s[7]<=caps[1]]
   # Immediately extend preserved routes with newly available direct jumps.
   for s in list(beam):
    for k,n in enumerate(s[6:8]):
     if n<caps[k]:
      for j in self.jumps(s[0][-1],k):
       if self.R[j]-s[2]:record(self.add(s,j,('tiltott','tudat')[k]))
   publish()
   for depth in range(self.limit+bool(self.flight)+sum(caps)+1):
    if stop() or time.monotonic()>=cutoff:break
    pool={}
    for s in beam:
     if stop() or time.monotonic()>=cutoff:break
     for ns in self.edges(s,caps,style,rng):
      record(ns); key=(ns[0][-1],ns[2],ns[3],*ns[4:]); pool.setdefault(key,ns)
     if time.monotonic()-last>.4:publish();last=time.monotonic()
    if not pool:break
    def rank(s):
     # Different workers trade current reward against remaining resources.
     return (len(s[2])-len(s[3])*.15+(self.limit-s[4])*(.12+.06*(style%3))+(sum(caps)-s[6]-s[7])*(.35+.25*(style%3))+(bool(self.flight)-s[5])*.25, rng.random())
    buckets={};beam=[]
    for s in sorted(pool.values(),key=rank,reverse=True):
     i=s[0][-1]; key=(i//H//8,i%H//8,*s[5:]); n=buckets.get(key,0)
     if n>=max(3,width//12):continue
     buckets[key]=n+1;beam.append(s)
     if len(beam)>=width:break
   seeds=sorted(best.values(),key=self.score,reverse=True)[:40];publish()
  publish()

def worker(args,seconds,style,out,event):
 try:
  search=Search(*args)
  if style==0:
   # Retain the proven previous search as an independent strategy, then
   # exhaustively test direct reward jumps from its best endpoints.
   from teleport import plan as baseline
   world,start,limit,wanted,avoided,sea,unknown,strict,flight,tp=args
   deadline=time.monotonic()+seconds*.65
   configs=sorted(((a,b) for a in range(tp[0][0]+1) for b in range(tp[1][0]+1)),key=lambda t:(-sum(t),t[0]))
   for a,b in configs:
    if event.is_set() or time.monotonic()>deadline:break
    cfg=((a,*tp[0][1:]),(b,*tp[1][1:]))
    try: routes=baseline(world,start,None,limit,wanted,avoided,sea,unknown,strict,flight,cfg,lambda:event.is_set() or time.monotonic()>deadline,'fast')
    except Cancelled:break
    states=[]
    for _,p,_,_,moves in routes:
     s=search.initial()
     for j,i in enumerate(p[1:],1):s=search.add(s,i,moves.get(str(j),'walk'))
     states.append(s)
     # Greedily extend with best legal new reward, preserving each prefix.
     for _ in range(limit+5):
      if event.is_set() or time.monotonic()>deadline:break
      candidates=(v for v in search.edges(s,(tp[0][0],tp[1][0]),style,random.Random(0)) if len(v[2])>len(s[2]))
      v=max(candidates,key=search.score,default=None)
      if v is None:break
      s=v;states.append(s)
    if states:out.put(('routes',states))
   search.run(max(.1,seconds*.35),style,lambda r:out.put(('routes',r)),event.is_set)
  else:search.run(seconds,style,lambda r:out.put(('routes',r)),event.is_set)
 except Exception as e:out.put(('error',repr(e)))
 finally:out.put(('done',style))

def plan(world,start,limit,wanted,avoided,sea,unknown,strict,flight,teleports,cancel,optimization,progress=None):
 if cancel():raise Cancelled()
 seconds,n={'fast':(2,1),'deep':(10,3),'max':(30,5)}[optimization]; n=min(n,max(1,(os.cpu_count() or 2)-1)); args=(world,start,limit,wanted,avoided,sea,unknown,strict,flight,teleports)
 ctx=mp.get_context('spawn'); out=ctx.Queue(); event=ctx.Event(); procs=[]; best={}; started=time.monotonic(); done=0; errors=[]
 try:
  for i in range(n):
   p=ctx.Process(target=worker,args=(args,seconds,i,out,event),daemon=True);p.start();procs.append(p)
  while done<n and time.monotonic()-started<seconds+4:
   if cancel():break
   try:kind,val=out.get(timeout=.1)
   except queue.Empty:
    if not any(p.is_alive() for p in procs):break
    continue
   if kind=='done':done+=1
   elif kind=='error':errors.append(val)
   else:
    for s in val:
     i=s[0][-1]; key=(i//H//5,i%H//5,s[6],s[7]); old=best.get(key)
     if old is None or Search.score(s)>Search.score(old):best[key]=s
    if progress and best:progress(max(len(s[2]) for s in best.values()),time.monotonic()-started,n-done)
 finally:
  event.set()
  for p in procs:
   p.join(.15)
   if p.is_alive():p.terminate();p.join()
  out.cancel_join_thread();out.close()
 if not best and errors:raise RuntimeError('; '.join(errors))
 if not best and cancel():raise Cancelled()
 chosen=[]
 for s in sorted(best.values(),key=Search.score,reverse=True):
  cells=set(s[0][1:]);
  if any(len(cells&set(q[0][1:]))/max(1,len(cells|set(q[0][1:])))>=.65 for q in chosen):continue
  chosen.append(s)
  if len(chosen)==5:break
 return [(f'{n+1}. útvonal',list(p),len(r),len(v),{str(j):k for j,k in enumerate(m,1) if k!='walk'}) for n,(p,m,r,v,w,f,a,b) in enumerate(chosen)]
