from model import W,H
from routing import plan,Cancelled
class World:
 terrain=[15]*(W*H)
 objects={}
if __name__ == "__main__":
 w=World(); w.terrain=list(w.terrain); w.objects=dict(w.objects); a=100*H+50
 # Two isolated clusters, only a teleport can connect them.
 for x in [100,101,102,120,121,122]:
  i=x*H+50; w.terrain[i]=5; w.objects[i]=[(6,1,'target')]
 for mode in ('fast','deep','max'):
  r=plan(w,a,None,4,{(6,1)},set(),teleports=((1,25,False),(0,1,False)),optimization=mode)
  assert r[0][2]==6,r
  assert len(r[0][1])-1-len(r[0][4])==4 and list(r[0][4].values())==['tiltott'],r
  r=plan(w,a,None,4,{(6,1)},set(),optimization=mode)
  assert r[0][2]==3 and not r[0][4],r
 try: plan(w,a,None,4,{(6,1)},set(),cancel=lambda:True)
 except Cancelled: pass
 else: raise AssertionError('cancel')
 print('Optimization tests OK')
