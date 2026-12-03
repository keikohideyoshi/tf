from PySide6.QtWidgets import *
from PySide6.QtCore import Qt
from commander_data import parse
import uuid,re
class Commander(QGroupBox):
    def __init__(self,cfg,save,parent=None):
        super().__init__('Fordulótervező',parent); self.cfg=cfg; self.save=save; self.state=cfg.setdefault('commander',{}); self.profiles=self.state.setdefault('profiles',{}); self.key=None; self.sig=None; self.data={}; self.profile=None
        self.setMinimumWidth(260); l=QVBoxLayout(self); self.heading=QLabel(); self.heading.setWordWrap(True); l.addWidget(self.heading)
        self.scroll=QScrollArea(); self.scroll.setWidgetResizable(True); l.addWidget(self.scroll,1); self.body=QWidget(); self.scroll.setWidget(self.body); self.layout=QVBoxLayout(self.body)
        h=QHBoxLayout(); self.edit=QPushButton('Checklist…'); self.edit.clicked.connect(self.editor); h.addWidget(self.edit); self.reset=QPushButton('Pipák törlése'); self.reset.clicked.connect(self.clear_checks); h.addWidget(self.reset); l.addLayout(h)
    def update_round(self,c,row):
        key=c['id'] if c else None; sig=(key,)
        if row:
            n,p=row
            try:s=p.stat(); sig+=(n,str(p),s.st_mtime_ns,s.st_size)
            except OSError:sig+=(n,str(p))
        if sig==self.sig:return
        self.sig=sig; self.key=key; self.data={}; self.profile=None; self.heading.setText('Válassz karaktert.' if not c else c['name']+ (' • '+str(row[0])+'. forduló' if row else ' • Nincs forduló'))
        if c:
            self.profile=self.profiles.setdefault(key,{'entries':[],'thresholds':{},'checks':{}})
            if row:
                if self.profile.get('round')!=row[0]:self.profile.update(round=row[0],checks={}); self.save()
                try:self.data=parse(row[1])
                except Exception as e:self.heading.setText(self.heading.text()+'\nOlvasási hiba: '+str(e))
        self.render()
    def clear_checks(self):
        if self.profile:self.profile['checks']={}; self.save(); self.render()
    def color(self,value,limits):
        if value is None:return '#888888'
        if not limits:return None
        return '#c43f43' if value<limits[0] else '#b48a24' if value<limits[1] else '#31975b'
    def line(self,name,value,display,limits=None,bar=False):
        h=QHBoxLayout(); a=QLabel(name); a.setWordWrap(True); h.addWidget(a,1); b=QLabel(display); color=self.color(value,limits); b.setStyleSheet('font-weight:bold;'+('color:'+color+';' if color else '')); h.addWidget(b); self.layout.addLayout(h)
        if bar and value is not None:
            p=QProgressBar(); p.setRange(0,100); p.setValue(min(100,max(0,value))); p.setTextVisible(False); p.setFixedHeight(7); self.layout.addWidget(p)
    def render(self):
        while self.layout.count():
            i=self.layout.takeAt(0)
            if i.widget():i.widget().deleteLater()
            if i.layout():
                while i.layout().count():
                    j=i.layout().takeAt(0)
                    if j.widget():j.widget().deleteLater()
        self.edit.setEnabled(self.profile is not None); self.reset.setEnabled(self.profile is not None)
        if not self.profile:return
        d=self.data; limits=self.profile.get('thresholds',{}); coord=d.get('coord'); label=QLabel(('Táborhely: '+','.join(map(str,coord))+'\n'+d['zone']) if coord else 'Táborhely: ?'); label.setWordWrap(True); self.layout.addWidget(label)
        for k,name in [('vp','Varázspont'),('pp','Pszi pont'),('tu','Tudatpont'),('tvp','Elkölthető TVP')]:
            v=d.get(k); val=None; display='?'
            if v is not None:
                if k in ('vp','pp'):
                    if v[0]:val=round(v[1]*100/v[0]); display=f'{val}%  ({v[1]:,}/{v[0]:,})'.replace(',',' ')
                else:val=v[1] if k=='tu' else v; display=f'{val:,}'.replace(',',' ')
            self.line(name,val,display,limits.get(k),k in ('vp','pp'))
        self.layout.addWidget(QLabel('Figyelt tárgyak és emlékeztetők'))
        for e in self.profile['entries']:
            if e['type']=='reminder':
                b=QCheckBox(e['name']); b.setChecked(self.profile['checks'].get(e['id'],False)); b.toggled.connect(lambda checked,i=e['id']:self.check(i,checked)); self.layout.addWidget(b)
            else:
                stock=d.get('items'); bank=d.get('bank'); val=sum(stock.get(i,0) for i in e['ids']) if stock is not None else None; reserve=sum(bank.get(i,0) for i in e['ids']) if bank is not None else None
                self.line(e['name'],val,('?' if val is None else f'{val} db')+(f' ({reserve} db)' if reserve else ''),e.get('limits'))
        self.layout.addStretch()
    def check(self,i,v):self.profile['checks'][i]=v; self.save()
    def editor(self):
        import copy
        entries=copy.deepcopy(self.profile['entries']); thresholds=copy.deepcopy(self.profile.get('thresholds',{})); d=QDialog(self); d.setWindowTitle('Checklist szerkesztése'); d.resize(520,480); l=QVBoxLayout(d); lst=QListWidget(); l.addWidget(lst)
        def reload():
            lst.clear()
            for e in entries:lst.addItem(e['name']+(' • '+', '.join(map(str,e['ids'])) if e['type']=='item' else ' • emlékeztető'))
        def edit(add=False):
            i=lst.currentRow()
            if not add and i<0:return
            e={'id':uuid.uuid4().hex,'type':'item','name':'','ids':[]} if add else entries[i].copy(); dlg=QDialog(d); f=QFormLayout(dlg); name=QLineEdit(e['name']); typ=QComboBox(); typ.addItems(['Tárgy','Emlékeztető']); typ.setCurrentIndex(e['type']=='reminder'); ids=QLineEdit(', '.join(map(str,e.get('ids',[])))); lim=QLineEdit(', '.join(map(str,e.get('limits') or []))); f.addRow('Név',name); f.addRow('Típus',typ); f.addRow('Tárgyazonosítók',ids); f.addRow('Sárga, zöld minimum (opcionális)',lim); buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); f.addRow(buttons); buttons.rejected.connect(dlg.reject)
            def accept():
                try:
                    if not name.text().strip():raise ValueError()
                    e.update(name=name.text().strip(),type='item' if typ.currentIndex()==0 else 'reminder')
                    if e['type']=='item':
                        e['ids']=list(dict.fromkeys(map(int,re.split(r'[,;\s]+',ids.text().strip().replace('#',''))))); assert all(x>0 for x in e['ids']); e['limits']=read_limits(lim.text())
                except (ValueError,AssertionError):QMessageBox.warning(dlg,'Hiba','Ellenőrizd a nevet, az azonosítókat és a határértékeket.'); return
                dlg.accept()
            buttons.accepted.connect(accept)
            if dlg.exec():
                if add:entries.append(e)
                else:entries[i]=e
                reload()
        def move(delta):
            i=lst.currentRow(); j=i+delta
            if 0<=i<len(entries) and 0<=j<len(entries):entries[i],entries[j]=entries[j],entries[i]; reload(); lst.setCurrentRow(j)
        def remove():
            i=lst.currentRow()
            if i>=0:entries.pop(i); reload()
        h=QHBoxLayout()
        for name,fn in [('+ Új',lambda:edit(True)),('Szerkesztés',edit),('Törlés',remove),('↑',lambda:move(-1)),('↓',lambda:move(1))]:
            b=QPushButton(name); b.clicked.connect(lambda checked=False,fn=fn:fn()); h.addWidget(b)
        l.addLayout(h); f=QFormLayout(); fields={}
        for k,name in [('vp','Varázspont %'),('pp','Pszi pont %'),('tu','Tudatpont'),('tvp','TVP')]:
            fields[k]=QLineEdit(', '.join(map(str,thresholds.get(k) or []))); f.addRow(name,fields[k])
        l.addWidget(QLabel('Határértékek: sárga minimum, zöld minimum (üres = nincs)')); l.addLayout(f); b=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); l.addWidget(b); b.rejected.connect(d.reject)
        def accept():
            try:
                for k,w in fields.items():thresholds[k]=read_limits(w.text())
            except ValueError:QMessageBox.warning(d,'Hiba','Két növekvő, nemnegatív egész szám szükséges.'); return
            d.accept()
        b.accepted.connect(accept); reload()
        if d.exec():self.profile.update(entries=entries,thresholds=thresholds); self.save(); self.render()
def read_limits(s):
    if not s.strip():return None
    a=list(map(int,re.split(r'[,;\s]+',s.strip())))
    if len(a)!=2 or not 0<=a[0]<=a[1]:raise ValueError()
    return a
