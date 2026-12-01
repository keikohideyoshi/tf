from model import World,H
from routing import plan
if __name__=='__main__':
 w=World('data/map.dat')
 for t in (0,1):
  r=plan(w,734*H+83,None,14,{(14,2695),(14,2707)},set(),True,True,False,10,((t,100,False),(1,199,False)),optimization='deep')
  print(t,[(a,len(p)-1-len(f),f) for _,p,a,b,f in r],flush=True)
