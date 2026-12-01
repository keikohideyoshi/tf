import urllib.request, zipfile, tempfile, os, shutil, hashlib
from pathlib import Path
from model import World
URL='https://beholder.hu/terkep/map.zip'
def download(target):
 target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=target.parent) as d:
  p=Path(d)/'map.zip'
  with urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'TF Atlas/0.6'}),timeout=20) as r, p.open('wb') as f:
   data=r.read(20_000_001)
   if len(data)>20_000_000: raise ValueError('Túl nagy ZIP')
   f.write(data)
  with zipfile.ZipFile(p) as z:
   for n,limit in [('map.dat',9461760),('map.lst',2000000)]:
    if z.getinfo(n).file_size>limit: raise ValueError('Érvénytelen fájlméret')
   if z.testzip(): raise ValueError('Sérült ZIP')
  w=World(p)
  if not w.names: raise ValueError('Hiányzó objektumnevek')
  if target.exists() and target.read_bytes()==p.read_bytes(): return w,False
  if target.exists(): shutil.copy2(target,target.with_suffix('.bak.zip'))
  os.replace(p,target); return w,True
