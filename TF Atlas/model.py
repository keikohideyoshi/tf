import struct, zipfile
from pathlib import Path
W,H=840,128
NAMES=['Ismeretlen, nem felderített mező','Tenger','Tengerpart','Kiégett föld','Félig kiégett föld','Síkság','Város','Ritka erdő','Sűrű erdő','Dombság','Alacsony hegység','Magas hegység','Sivatag','Mocsár','Bozót','Síkokat elválasztó mező','Víz Síkja','Föld Síkja','Levegő Síkja','Tűz Síkja','Daxx romok','Daxx hold']
REC=struct.Struct('<44H')
class World:
 def __init__(self,path):
  path=Path(path)
  if path.suffix.lower()=='.zip':
   with zipfile.ZipFile(path) as z: raw=z.read('map.dat'); names=z.read('map.lst') if 'map.lst' in z.namelist() else b''
  else:
   raw=path.read_bytes(); p=path.with_name('map.lst'); names=p.read_bytes() if p.exists() else b''
  if len(raw)!=W*H*REC.size: raise ValueError('Nem megfelelő map.dat méret (840 × 128 × 88 bájt szükséges).')
  self.raw=raw; self.terrain=[r[0] for r in REC.iter_unpack(raw)]
  if max(self.terrain)>=len(NAMES): raise ValueError('Ismeretlen terepkód.')
  self.names={}
  for line in names.decode('cp1250',errors='replace').splitlines():
   p=line.split(maxsplit=2)
   if len(p)==3 and p[0].isdigit() and p[1].isdigit(): self.names[int(p[0]),int(p[1])]=p[2]
  self.objects={}
  for i,r in enumerate(REC.iter_unpack(raw)):
   objs=[(a,b,self.names.get((a,b),f'Ismeretlen #{b}')) for a,b in zip(r[3:43:2],r[4:43:2]) if a in range(1,18)]
   if objs: self.objects[i]=objs
 def geo(self,x,y):
  r=REC.unpack_from(self.raw,(x*H+y)*88)
  return self.names.get((999,r[-1]),'')
 def cell(self,x,y):
  if not (0<=x<W and 0<=y<H): raise IndexError('Érvénytelen koordináta')
  r=REC.unpack_from(self.raw,(x*H+y)*88)
  return r[0],[(a,b,self.names.get((a,b),'Ismeretlen objektum')) for a,b in zip(r[3:43:2],r[4:43:2]) if a]

import unicodedata
CATS=dict(enumerate(['Növények és gyűjthető tárgyak','Másznivalók','Vízlelőhelyek','Épületek','Speciális tereptárgyak','Szörnyfészkek','Oltárak','Labirintusok','Rúnakövek','Kohók, bányák és építmények','Különleges építmények','Építhető épületek','Templomok','Csatamezők és táborok','Többszemélyes kaland infója','Többszemélyes kaland teljesítési helye','NPC'],1))
def fold(s): return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c))
