import multiprocessing as mp,time,queue,os
from teleport import plan as search
from terrain import counts
from legacy import Cancelled

def worker(args,prefs,priority,mode,seconds,out,event):
 try:
  r=search(*args,event.is_set,mode,prefs,priority,time.monotonic()+seconds)
  out.put(r)
 except Cancelled:out.put([])
 except Exception as e:out.put(str(e))
def plan(world,start,end,limit,wanted,avoided,sea,unknown,strict,flight,teleports,cancel,optimization,progress,prefs,priority):
 seconds,n={'fast':(2,1),'deep':(10,3),'max':(30,5)}[optimization]; n=min(n,max(1,(os.cpu_count() or 2)-1)); ctx=mp.get_context('spawn'); out=ctx.Queue(); event=ctx.Event(); ps=[]; routes=[]; errors=[]; t=time.monotonic()
 args=(world,start,end,limit,wanted,avoided,sea,unknown,strict,flight,teleports)
 try:
  for i in range(n):
   mode=[optimization,'fast','deep','max','deep'][i]; p=ctx.Process(target=worker,args=(args,prefs,priority,mode,seconds,out,event));p.start();ps.append(p)
  for i in range(n):
   while not cancel() and time.monotonic()-t<seconds+5:
    try:r=out.get(timeout=.1);break
    except queue.Empty:continue
   else:break
   if isinstance(r,str):errors.append(r)
   else:routes.extend(r)
   if progress and routes:progress(max(r[2] for r in routes),time.monotonic()-t,n-i-1)
 finally:
  event.set()
  for p in ps:
   p.join(.2)
   if p.is_alive():p.terminate();p.join()
  out.close()
 if not routes and errors:raise RuntimeError('; '.join(errors))
 if not routes and cancel():raise Cancelled()
 def rank(r):
  _,p,a,b,f=r;good,bad=counts(world,p,prefs); obj=(a,-b);terr=(-bad,good)
  return (terr+obj if priority=='terrain' else obj+terr)+(-len(p),)
 chosen=[]
 for r in sorted(routes,key=rank,reverse=True):
  if any(r[1]==q[1] and r[4]==q[4] for q in chosen):continue
  chosen.append(r)
  if len(chosen)==5:break
 return [(f'{i}. útvonal',*r[1:]) for i,r in enumerate(chosen,1)]
