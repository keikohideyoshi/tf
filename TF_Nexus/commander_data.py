import re,json,email,email.policy
from pathlib import Path
from html.parser import HTMLParser
ZONES=json.loads(Path(__file__).with_name('zones.json').read_text())
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.tables=[]; self.stack=[]; self.text=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('style','script'): self.skip+=1
        if tag=='table':
            t=[]; self.tables.append(t); self.stack.append(t)
        if tag=='td' and self.stack: self.stack[-1].append([dict(attrs).get('class',''),''])
    def handle_endtag(self,tag):
        if tag in ('style','script'): self.skip=max(0,self.skip-1)
        if tag=='table' and self.stack:self.stack.pop()
    def handle_data(self,data):
        if self.skip:return
        self.text.append(data)
        if self.stack and self.stack[-1]:self.stack[-1][-1][1]+=data

# A tartóban megadott mennyiség már összesített készlet.
CONTENTS = re.compile(r"\[\s*(?:benne|bennük)\s+([0-9]+(?:[ \u00a0\u202f][0-9]{3})*)\s+[^\[\]#]*?\(\s*#(\d+)\s*\)", re.IGNORECASE)

def parse(path):
    b=Path(path).read_bytes()
    if Path(path).suffix.lower() in ('.mhtml','.mht'):
        b=next(p.get_payload(decode=True) for p in email.message_from_bytes(b,policy=email.policy.default).walk() if p.get_content_type()=='text/html')
    try:h=b.decode('utf-8-sig')
    except UnicodeDecodeError:h=b.decode('iso8859-2')
    p=Parser(); p.feed(h); text=' '.join(' '.join(p.text).split()); out={}
    for key,label in [('vp','Varázspont'),('pp','Pszi pont'),('tu','Tudatpont')]:
        m=re.findall(label+r'\s*:\s*(\d+)\s*/\s*(\d+)',text); out[key]=tuple(map(int,m[-1])) if m else None
    m=re.findall(r'A következő körben tehát\s+([\d ]+)\s+pontot költhetsz el',text); out['tvp']=int(m[-1].replace(' ','')) if m else None
    m=re.findall(r'(\d+)\s*,\s*(\d+)\s+mezőn táborozol',text); out['coord']=tuple(map(int,m[-1])) if m else None
    out['zone']=next((n for n,a,b,c,d in ZONES if out['coord'] and a<=out['coord'][0]<=b and c<=out['coord'][1]<=d),'Ismeretlen terület')
    for key,heading in [('items','NÁLAD LÉVŐ TÁRGYAK'),('bank','TÁRGYAID A BANK SZÉFJÉBEN')]:
        out[key]=None
        for t in p.tables:
            if not t or not t[0][1].strip().startswith(heading):continue
            stock={}
            for i,(cls,val) in enumerate(t[:-2]):
                if 'tdb' not in cls.split():continue
                q=val.strip().replace(' ',''); m=re.search(r'\(\s*#(\d+)\s*\)',t[i+2][1]);
                if q.isdigit() and m: stock[int(m[1])]=stock.get(int(m[1]),0)+int(q)
            for cls,val in t:
                for m in CONTENTS.finditer(val):
                    qty=int(re.sub(r'\s+', '', m[1])); item=int(m[2])
                    stock[item]=stock.get(item,0)+qty
            out[key]=stock; break
    return out
