from legacy import plan as oldplan, Cancelled
from teleport import plan as newplan
def plan(world,start,end,limit,wanted,avoided,sea=False,unknown=False,strict=False,flight=0,teleports=((0,100,False),(0,200,False)),cancel=lambda:False,optimization="deep",progress=None,prefs=None,priority="objects"):
 if prefs:
  from terrain_parallel import plan as preferred
  return preferred(world,start,end,limit,wanted,avoided,sea,unknown,strict,flight,teleports,cancel,optimization,progress,prefs,priority)
 if end is None and wanted:
  from advanced import plan as advancedplan
  return advancedplan(world,start,limit,wanted,avoided,sea,unknown,strict,flight,teleports,cancel,optimization,progress)
 if end is not None and not any(t[0] for t in teleports):
  return [(n,p,a,b,{} if f<0 else {str(f):'flight'}) for n,p,a,b,f in oldplan(world,start,end,limit,wanted,avoided,sea,unknown,strict,flight,cancel)]
 return newplan(world,start,end,limit,wanted,avoided,sea,unknown,strict,flight,teleports,cancel,optimization)
