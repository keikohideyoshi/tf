from collections import Counter
from model import NAMES

def counts(world,path,prefs):
 c=Counter(world.terrain[i] for i in set(path[1:]) - {path[0]})
 return sum(n for t,n in c.items() if prefs.get(t)==1),sum(n for t,n in c.items() if prefs.get(t)==-1)
def score(world,s,prefs,priority):
 p,m,r,v,w,f,a,b=s
 good,bad=counts(world,p,prefs)
 obj=(len(r),-len(v)); terr=(-bad,good)
 return (terr+obj if priority=='terrain' else obj+terr)+(-w,-a-b,-f)
def summary(world,path):
 return ', '.join(f'{NAMES[t]}: {n}' for t,n in sorted(Counter(world.terrain[i] for i in path[1:]).items())) or 'Nincs mozgás'
