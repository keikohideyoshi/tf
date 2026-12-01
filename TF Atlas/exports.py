import csv, math
from model import H,NAMES
from terrain import summary,counts
LABELS={'flight':'Repülés','tiltott':'Tiltott teleport','tudat':'Tudatáthelyezés'}
HEAD=['Útvonal','Sorszám','Mozgás','X','Y','Távolság','Terep','Objektumok']
def rows(routes,world):
 for n,p,a,b,f in routes:
  for j,k in enumerate(p):
   x,y=divmod(k,H); d=0; move='Kezdőmező'
   if j:
    u,v=divmod(p[j-1],H); dx,dy=x-u,y-v; typ=f.get(str(j)); direction=('É' if dy<0 else 'D' if dy>0 else '')+('K' if dx>0 else 'Ny' if dx<0 else '')
    move=LABELS.get(typ,direction); d=round(math.hypot(dx,dy),2) if typ in ('tiltott','tudat') else max(abs(dx),abs(dy))
    if typ=='flight': move+=' '+direction
   yield [n,j,move,x,y,d,NAMES[world.terrain[k]],', '.join(f'{name} (#{b})' for a,b,name in world.objects.get(k,[]))]
def export(path,routes,world,priority="objects",prefs=None):
 prefs=prefs or {}; label="Tereptípusok" if priority=="terrain" else "Objektumok"
 extra=["Prioritás","Terepstatisztika","Kedvező mezők","Kerülendő mezők"]
 def info(r):return [label,summary(world,r[1]),*counts(world,r[1],prefs)]
 from pathlib import Path
 ext=Path(path).suffix.lower(); data=list(rows(routes,world))
 if ext=='.csv':
  with open(path,'w',encoding='utf-8-sig',newline='') as f: w=csv.writer(f,delimiter=';'); w.writerow(HEAD+extra); w.writerows(row+info(r) for r in routes for row in rows([r],world))
 elif ext=='.txt':
  with open(path,'w',encoding='utf-8') as f:
   for n,p,a,b,m in routes:
    f.write(f'\n{n} | {a} kívánt | {b} kerülendő\nPrioritás: {label}\nTerep: {summary(world,p)}\nKedvező/kerülendő: {counts(world,p,prefs)}\n');
    for r in rows([(n,p,a,b,m)],world): f.write(f'{r[1]}. {r[2]} → {r[3]},{r[4]} | {r[5]} mező | {r[6]} | {r[7]}\n')
 elif ext=='.xlsx':
  from openpyxl import Workbook
  from openpyxl.styles import Font,PatternFill,Alignment
  from openpyxl.utils import get_column_letter
  wb=Workbook(); s=wb.active; s.title='Összesítés'; s.append(['Útvonal','Kívánt','Kerülendő','Gyalogos','Repülés','Tiltott teleport','Tudatáthelyezés','Cél']+extra)
  for n,p,a,b,m in routes:
   s.append([n,a,b,len(p)-1-len(m),list(m.values()).count('flight'),list(m.values()).count('tiltott'),list(m.values()).count('tudat'),str(divmod(p[-1],H))]+info((n,p,a,b,m)))
  for i,r in enumerate(routes,1):
   sh=wb.create_sheet(f'Útvonal {i}'); sh.append(HEAD)
   for row in rows([r],world): sh.append(row)
  for sh in wb:
   sh.freeze_panes='A2'; sh.auto_filter.ref=sh.dimensions
   for c in sh[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='263747')
   for col in sh.columns:
    sh.column_dimensions[get_column_letter(col[0].column)].width=min(80,max(12,max(len(str(c.value or '')) for c in col)+2))
  wb.save(path)
 else: raise ValueError('Ismeretlen exportformátum')
