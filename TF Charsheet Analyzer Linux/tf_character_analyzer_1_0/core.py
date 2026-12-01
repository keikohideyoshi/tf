import sqlite3,re,datetime as dt, pathlib, hashlib, csv, zipfile, io
from collections import defaultdict
from bs4 import BeautifulSoup
from tf_parser import extract,parse,get_html
from tf_character_analyzer import init,EXCLUDED
from tf_report import BASICS,COMBAT_ORDER,report
EXT={'.htm','.html','.mht','.mhtml'}
def connect(path):
    c=sqlite3.connect(path);init(c);c.executescript('''CREATE TABLE IF NOT EXISTS profiles(name TEXT PRIMARY KEY,ident TEXT,folder TEXT DEFAULT '',picture TEXT DEFAULT '',auto INTEGER DEFAULT 1,notes TEXT DEFAULT ''); CREATE TABLE IF NOT EXISTS metadata(character TEXT,turn INTEGER,date TEXT,path TEXT,priority INTEGER,PRIMARY KEY(character,turn)); CREATE TABLE IF NOT EXISTS scanned(path TEXT PRIMARY KEY,digest TEXT);''');return c

def ingest(c,path):
    p=pathlib.Path(path).resolve(); digest=hashlib.sha256(p.read_bytes()).hexdigest()
    if c.execute('SELECT digest FROM scanned WHERE path=?',(str(p),)).fetchone()==(digest,):return 'Kihagyva: '+p.name
    soup=BeautifulSoup(get_html(p),'html.parser');doc=extract(p,soup);v=parse(doc);name=doc['character'];t=doc['turn'];text=soup.get_text(' ',strip=True)
    title=soup.title.get_text(' ',strip=True) if soup.title else '';m=re.match(r'(.+?)\s+\d+\.\s*fordulója',title,re.I)
    if m:name=m[1].strip()
    if t is None or 'Szint' not in v['stats']:raise ValueError('Hiányzó fordulószám vagy karakterlap')
    m=re.search(r'KALANDOZÓ:\s*#(\d+)',text,re.I);ident=m[1] if m else None
    old=c.execute('SELECT name FROM profiles WHERE ident=?',(ident,)).fetchone() if ident else None
    if old:name=old[0]
    conflict=c.execute('SELECT ident FROM profiles WHERE name=?',(name,)).fetchone()
    if conflict and conflict[0] and ident and conflict[0]!=ident:raise ValueError('Azonos név, eltérő karakterazonosító')
    priority=2 if p.suffix.lower() in ('.mht','.mhtml') else 1
    old=c.execute('SELECT priority FROM metadata WHERE character=? AND turn=?',(name,t)).fetchone()
    if old and old[0]>priority:return 'MHTML elsőbbség: '+p.name
    date=None;m=re.search(r'Betáplálva:\s*(\d{4})\.\s*([\w]+)\.?\s*(\d{1,2})\.?(?:\s*(\d{1,2})h:(\d{2}))?',text,re.I)
    if m:
        months='jan feb már ápr máj jún júl aug sze okt nov dec'.split()
        try:date=dt.datetime(int(m[1]),months.index(m[2].lower()[:3])+1,int(m[3]),int(m[4] or 0),int(m[5] or 0)).isoformat()
        except ValueError:pass
    def num(pattern):
        m=re.search(pattern,text,re.I);return int(re.sub(r'\s','',m[1])) if m else None
    met=[num(x) for x in [r'Ebben a fordulóban\s+([\d\s]+)\s+TP-t kaptál',r'összesen\s+[\d\s]+\s+szörnyet\s*\(([\d\s]+)\s+ebben a körben\)',r'Jelenleg\s+([\d\s]+)\s+TP-d van',r'Eddig összesen\s+([\d\s]+)\s+szörnyet']]
    with c:
        c.execute('INSERT INTO profiles(name,ident) VALUES (?,?) ON CONFLICT(name) DO UPDATE SET ident=coalesce(profiles.ident,excluded.ident)',(name,ident))
        c.execute('INSERT INTO turns VALUES (?,?,?,?) ON CONFLICT(character,turn) DO UPDATE SET source=excluded.source,imported_at=excluded.imported_at',(name,t,p.name,dt.datetime.now().isoformat()))
        for table in ('stats','skills','items'):c.execute(f'DELETE FROM {table} WHERE character=? AND turn=?',(name,t))
        c.executemany('INSERT INTO stats VALUES (?,?,?,?,?,?)',[(name,t,k,x['base'],x['effective'],x['raw']) for k,x in v['stats'].items() if k not in EXCLUDED])
        c.executemany('INSERT INTO skills VALUES (?,?,?,?,?,?,?)',[(name,t,k,x['group'],x['level'],x['progress'],x['raw']) for k,x in v['skills'].items()])
        c.executemany('INSERT INTO items VALUES (?,?,?,?,?,?,?)',[(name,t,g,k,x['name'],x['quantity'],x['description']) for g,items in v['items'].items() for k,x in items.items()])
        c.execute('INSERT OR REPLACE INTO turn_metrics VALUES (?,?,?,?,?,?)',(name,t,*met));c.execute('INSERT OR REPLACE INTO metadata VALUES (?,?,?,?,?)',(name,t,date,str(p),priority));c.execute('INSERT OR REPLACE INTO scanned VALUES (?,?)',(str(p),digest))
    return f'{name} · {t}'

def load(c,name):
    turns={t:{'date':d,'source':s,'stats':{},'skills':{},'xp':None,'kills':None,'total_kills':None,'total_xp':None} for t,s,d in c.execute('SELECT t.turn,t.source,m.date FROM turns t LEFT JOIN metadata m ON t.character=m.character AND t.turn=m.turn WHERE t.character=? ORDER BY t.turn',(name,))}
    for t,n,b,e in c.execute('SELECT turn,name,base,effective FROM stats WHERE character=?',(name,)):
        if t in turns and n not in EXCLUDED:turns[t]['stats'][n]=(b,e)
    for t,n,l in c.execute('SELECT turn,name,level FROM skills WHERE character=?',(name,)):
        if t in turns:turns[t]['skills'][n]=l
    for t,*vals in c.execute('SELECT turn,xp,kills,total_xp,total_kills FROM turn_metrics WHERE character=?',(name,)):
        if t in turns:turns[t].update(zip(('xp','kills','total_xp','total_kills'),vals))
    for t,v in turns.items():
        prev=turns.get(t-1)
        if v['kills'] is None and prev and v['total_kills'] is not None and prev['total_kills'] is not None and v['total_kills']>=prev['total_kills']:v['kills']=v['total_kills']-prev['total_kills']
    return turns

def val(v,n):
    if n in ('xp','kills'):return v[n]
    return v['stats'].get(n,(None,None))[0] if n in v['stats'] else v['skills'].get(n)
def compare(data,a,b,names):
    rows=[]
    for n in names:
        x,y=val(data[a],n),val(data[b],n);d=y-x if x is not None and y is not None else None
        ex,ey=data[a]['stats'].get(n,(None,None))[1],data[b]['stats'].get(n,(None,None))[1]
        rows.append((n,x,y,d,ey-ex if ex is not None and ey is not None else None))
    return rows

def records(data):
    rows=[]
    def best(label,values):
        if values:
            v,t,n=max(values);rows.append((label,v,t,data[t]['date'],n))
        else:rows.append((label,None,None,None,None))
    for k,label in [('xp','TP-rekord'),('kills','Harci rekord')]:best(label,[(v[k],t,'') for t,v in data.items() if v[k] is not None])
    for key,names,label in [('stats',BASICS,'Tulajdonságrekord'),('skills',set().union(*(v['skills'] for v in data.values())),'Szakértelemrekord')]:
        best(label,[(val(v,n)-val(data[t-1],n),t,n) for t,v in data.items() if t-1 in data for n in names if val(v,n) is not None and val(data[t-1],n) is not None and val(v,n)>val(data[t-1],n)])
    best('TP-csúcs / 10 forduló',[(sum(data[i]['xp'] for i in range(t-9,t+1)),t,f'{t-9}–{t}') for t in data if all(i in data and data[i]['xp'] is not None for i in range(t-9,t+1))])
    steps=[];last=None
    for t,v in data.items():
        if t-1 not in data or val(v,'Szint') is None or val(data[t-1],'Szint') is None:last=None;continue
        if val(v,'Szint')>val(data[t-1],'Szint'):
            if last is not None:steps.append((t-last,t,''))
            last=t
    if steps:
        v,t,n=min(steps);rows.append(('Leggyorsabb szintlépés',v,t,data[t]['date'],n))
    else:rows.append(('Leggyorsabb szintlépés',None,None,None,None))
    return rows

def datasets(data):
    result={'Fordulók':[['Forduló','Dátum','TP','Szörnyek','Szint']],'Tulajdonságok':[['Forduló','Mutató','Alap','Módosított']],'Szakértelmek':[['Forduló','Szakértelem','Szint']],'Rekordok':[['Rekord','Érték','Forduló','Dátum','Részlet'],*records(data)]}
    for t,v in data.items():
        result['Fordulók'].append([t,v['date'],v['xp'],v['kills'],val(v,'Szint')]);result['Tulajdonságok'].extend([t,n,*x] for n,x in v['stats'].items());result['Szakértelmek'].extend([t,n,x] for n,x in v['skills'].items())
    if data:result['Összehasonlítás']=[['Mutató','Első','Utolsó','Változás','Módosított változás'],*compare(data,min(data),max(data),['Szint',*BASICS,*COMBAT_ORDER,*sorted(set().union(*(v['skills'] for v in data.values())))])]
    return result
