from types import SimpleNamespace
from model import W,H
from routing import plan
from terrain import counts
if __name__=='__main__':
 s=100*H+50; a=s+1;b=s+H; w=SimpleNamespace(terrain=[15]*(W*H),objects={a:[(1,1,'A')],b:[(1,2,'B')]});w.terrain[s]=5;w.terrain[a]=13;w.terrain[b]=5
 for priority in ('objects','terrain'):
  r=plan(w,s,None,1,{(1,1)},set(),optimization='fast',prefs={13:-1,5:1},priority=priority); print(priority,r);assert r[0][1][-1]==(a if priority=='objects' else b)
 r=plan(w,s,a,1,{(1,1)},set(),optimization='fast',prefs={13:-2});assert not r
 r=plan(w,s,b,1,set(),set(),optimization='fast',prefs={5:1});assert r and r[0][1][-1]==b
 assert counts(w,[s,b,s,b],{5:1})==(1,0)
 print('OK')
