from model import W,H
from routing import plan
class World:
 terrain=[5]*(W*H)
 objects={}
if __name__ == "__main__":
 w=World(); w.terrain=list(w.terrain); w.objects=dict(w.objects); a=100*H+50; b=108*H+50; c=104*H+50
 w.objects={b:[(6,1,'cél')],c:[(6,2,'köztes')]}
 for kind,flight,teleports in [('flight',8,((0,100,False),(0,200,False))),('tiltott',0,((1,8,False),(0,200,False))),('tudat',0,((0,100,False),(1,8,False)))]:
  for end in (None,b):
   routes=plan(w,a,end,0,{(6,1)},set(),flight=flight,teleports=teleports)
   assert any(p==[a,b] and r==1 and f=={'1':kind} for _,p,r,v,f in routes), (kind,end,routes)
 print('Direct landing tests OK')
