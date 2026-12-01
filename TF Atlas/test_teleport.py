from model import H,W
from routing import plan
class World:
 terrain=[5]*(W*H); objects={}
if __name__ == "__main__":
 w=World(); w.terrain=list(w.terrain); w.objects=dict(w.objects); a=100*H+100;b=130*H+120
 T=lambda n,r,c=False:((n,r,c),(0,1,False))
 def run(a,b,t):return plan(w,a,b,0,set(),set(),teleports=t)
 assert run(a,b,T(1,37));assert not run(a,b,T(1,36));assert not run(a,b,T(0,100))
 b=150*H+100
 assert not run(a,b,T(1,100));assert run(a,b,T(1,100,True))
 w.terrain[b]=1;assert run(a,b,T(1,100,True));w.terrain[b]=0;assert run(a,b,T(1,100,True));w.terrain[b]=15;assert not run(a,b,T(1,100,True))
 print('OK')
