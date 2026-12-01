import math, heapq
from functools import lru_cache
from model import W,H
from legacy import Cancelled
ZONES=[(0,141,0,127),(142,220,0,127),(221,302,0,127),(303,429,0,127),(430,499,0,127),(500,627,0,127)]+[(x,x+39,y,y+39) for x in (630,672,714) for y in (2,44,86)]+[(756,837,2,83),(756,795,86,125),(798,837,86,125)]
@lru_cache(maxsize=W*H)
def zone(i):
 x,y=divmod(i,H)
 return next((n for n,(a,b,c,d) in enumerate(ZONES) if a<=x<=b and c<=y<=d),None)
def plan(world,start,end,limit,wanted,avoided,sea,unknown,strict,flight,teleports,cancel,optimization="deep",prefs=None,priority="objects",deadline=None):
 prefs=prefs or {}
 from terrain import score as terrain_score
 import time
 def check():
  if cancel(): raise Cancelled()
 def match(a,b,keys): return (a,b) in keys or (a,None) in keys
 R={}; V={}
 for i,objs in world.objects.items():
  r=frozenset((i,a,b) for a,b,n in objs if match(a,b,wanted)); v=frozenset((i,a,b) for a,b,n in objs if match(a,b,avoided))
  if r:R[i]=r
  if v:V[i]=v
 E=frozenset(); blocked={15}|({1} if not sea else set())|({0} if not unknown else set())
 def land(i):return world.terrain[i]!=15 and prefs.get(world.terrain[i])!=-2 and not(strict and i in V)
 def walk(i):return land(i) and world.terrain[i] not in blocked
 if not land(start) or (end is not None and not land(end)):return []
 def distance(a,b):
  x,y=divmod(a,H); u,v=divmod(b,H); return math.hypot(x-u,y-v)
 def near(a,b):
  x,y=divmod(a,H);u,v=divmod(b,H);return max(abs(x-u),abs(y-v))
 @lru_cache(None)
 def local(i,f):
  x,y=divmod(i,H); out=[]
  for dx in (-1,0,1):
   for dy in (-1,0,1):
    if not(dx or dy):continue
    for d in range(1,(flight if f else 1)+1):
     u,v=x+dx*d,y+dy*d
     if not(0<=u<W and 0<=v<H):break
     j=u*H+v
     if world.terrain[j]==15:break
     if walk(j):out.append(j)
  return out
 # Rank landing candidates by nearby rewards, endpoint proximity and spatial diversity.
 density={}
 for i,r in R.items():
  x,y=divmod(i,H)
  for u in range(max(0,x-2),min(W,x+3)):
   for v in range(max(0,y-2),min(H,y+3)):
    j=u*H+v; density[j]=density.get(j,0)+len(r)
 targets=sorted(density,key=lambda j:(-density[j],j))
 direct=sorted(R,key=lambda j:(-len(R[j]),-density[j],j))
 direct_byzone={}
 for j in direct:direct_byzone.setdefault(zone(j),[]).append(j)
 byzone={}
 for j in targets:byzone.setdefault(zone(j),[]).append(j)
 @lru_cache(maxsize=2048)
 def jumps(i,k):
  if not prefs:check()
  count,rad,cross=teleports[k]; x,y=divmod(i,H); z=zone(i)
  def ok(j):return j!=i and land(j) and (cross or (z is not None and zone(j)==z)) and distance(i,j)<=rad
  out=[]; buckets={}
  def add(j):
   if ok(j) and j not in out:out.append(j)
  if end is not None:
   add(end)
   u,v=divmod(end,H)
   if distance(i,end)>rad:
    t=rad/distance(i,end);u=round(x+(u-x)*t);v=round(y+(v-y)*t)
   for a in range(max(0,u-3),min(W,u+4)):
    for b in range(max(0,v-3),min(H,v+4)):add(a*H+b)
  # Reserve landing slots for actual reward cells, not just their surroundings.
  direct_buckets={}
  for j in (direct if cross else direct_byzone.get(z,[])):
   if ok(j):
    u,v=divmod(j,H); key=(u//12,v//12)
    if direct_buckets.get(key,0)<3:
     add(j);direct_buckets[key]=direct_buckets.get(key,0)+1
    if len(direct_buckets)>=24:break
  for j in (targets if cross else byzone.get(z,[])):
   if ok(j):
    u,v=divmod(j,H); key=(u//12,v//12)
    if buckets.get(key,0)<2:
     add(j);buckets[key]=buckets.get(key,0)+1
    if len(buckets)>=24:break
  for angle in range(16):
   for frac in (1,.5,.25):
    u=round(x+rad*frac*math.cos(angle*math.pi/8));v=round(y+rad*frac*math.sin(angle*math.pi/8))
    if 0<=u<W and 0<=v<H:add(u*H+v)
  if prefs:
   for dx in range(-rad,rad+1,max(1,rad//12)):
    for dy in range(-rad,rad+1,max(1,rad//12)):
     u,v=x+dx,y+dy
     if 0<=u<W and 0<=v<H and prefs.get(world.terrain[u*H+v])==1:add(u*H+v)
     if len(out)>=200:break
    if len(out)>=200:break
  return out
 width,quota,extensions={"fast":(96,8,8),"deep":(256,16,32),"max":(640,32,80)}[optimization]
 def score(s):
  p,m,r,v,w,f,a,b=s
  if prefs:return terrain_score(world,s,prefs,priority)
  return (len(r),-len(v),-w,-a-b,-f) if end is None else (len(r)-len(v),len(r),-len(v),-w,-a-b,-f)
 initial=((start,),(),R.get(start,E),V.get(start,E),0,0,0,0); beam=[initial]; best={}
 for depth in range(limit+flight.__bool__()+sum(t[0] for t in teleports)+1):
  if deadline and (time.monotonic()>=deadline or cancel()):break
  check(); candidates={}
  for s in beam:
   if deadline and (time.monotonic()>=deadline or cancel()):break
   check()
   p,m,r,v,w,f,a,b=s;i=p[-1]
   if end is None or i==end:
    key=(i//H//8,i%H//8) if end is None else (a,b,f)
    if key not in best or score(s)>score(best[key]):best[key]=s
   edges=[]
   if w<limit:edges.extend((j,'walk',w+1,f,a,b) for j in local(i,False))
   if flight and not f:edges.extend((j,'flight',w,1,a,b) for j in local(i,True))
   if a<teleports[0][0]:edges.extend((j,'tiltott',w,f,a+1,b) for j in jumps(i,0))
   if b<teleports[1][0]:edges.extend((j,'tudat',w,f,a,b+1) for j in jumps(i,1))
   for j,k,nw,nf,na,nb in edges:
    nr=r|R.get(j,E);nv=v|V.get(j,E); ns=(p+(j,),m+(k,),nr,nv,nw,nf,na,nb)
    key=(j,nr,nv,nw,nf,na,nb, frozenset(ns[0][1:]) if prefs else None)
    if key not in candidates:candidates[key]=ns
  def rank(s):
   p,m,r,v,w,f,a,b=s
   if prefs and end is None:return score(s)
   if end is None:return (len(r),-len(v),-w,-a-b,-f)
   remaining=(limit-w)*math.sqrt(2)+(flight if not f else 0)*math.sqrt(2)+sum((t[0]-n)*t[1] for t,n in zip(teleports,(a,b)))
   d=distance(p[-1],end)
   if prefs:return (d<=remaining, *score(s)[:-3], -d, *score(s)[-3:])
   return (d<=remaining, len(r)-len(v),-max(0,d-remaining),-d,-w,-a-b,-f)
  buckets={};beam=[]
  for s in sorted(candidates.values(),key=rank,reverse=True):
   p,m,r,v,w,f,a,b=s; i=p[-1];key=(f,a,b,i//H//32,i%H//32) if end is None else (f,a,b)
   if buckets.get(key,0)>=(quota if end is None else 8):continue
   buckets[key]=buckets.get(key,0)+1;beam.append(s)
   if len(beam)>=(width if end is None else 96):break
  if not beam:break
 # Extend promising complete routes with unused resources, including moves
 # through empty cells. Preserve original results if no improvement is found.
 if end is None:
  seeds=sorted(best.values(),key=score,reverse=True)[:extensions]
  for seed in seeds:
   frontier=[seed]; improved=seed
   remaining=limit-seed[4]+bool(flight)-seed[5]+sum(t[0]-n for t,n in zip(teleports,seed[6:8]))
   for _ in range(remaining):
    if deadline and (time.monotonic()>=deadline or cancel()):break
    check(); pool={}
    for p,m,r,v,w,f,a,b in frontier:
     i=p[-1]; edges=[]
     if w<limit:edges.extend((j,'walk',w+1,f,a,b) for j in local(i,False))
     if flight and not f:edges.extend((j,'flight',w,1,a,b) for j in local(i,True))
     if a<teleports[0][0]:edges.extend((j,'tiltott',w,f,a+1,b) for j in jumps(i,0))
     if b<teleports[1][0]:edges.extend((j,'tudat',w,f,a,b+1) for j in jumps(i,1))
     for j,k,nw,nf,na,nb in edges:
      nr=r|R.get(j,E);nv=v|V.get(j,E); ns=(p+(j,),m+(k,),nr,nv,nw,nf,na,nb)
      pool.setdefault((j,nr,nv,nw,nf,na,nb,frozenset(ns[0][1:]) if prefs else None),ns)
      if score(ns)>score(improved):improved=ns
    if not pool:break
    frontier=heapq.nlargest(quota,pool.values(),key=score)
   i=improved[0][-1];key=(i//H//8,i%H//8)
   if key not in best or score(improved)>score(best[key]):best[key]=improved
 chosen=[]
 for s in sorted(best.values(),key=score,reverse=True):
  p,m,r,v,w,f,a,b=s; cells=set(p[1:]);
  if chosen and any(len(cells&set(q[0][1:]))/max(1,len(cells|set(q[0][1:])))>=.65 for q in chosen):continue
  chosen.append(s)
  if len(chosen)==5:break
 return [(f'{n+1}. útvonal',list(p),len(r),len(v),{str(j):k for j,k in enumerate(m,1) if k!='walk'}) for n,(p,m,r,v,w,f,a,b) in enumerate(chosen)]
