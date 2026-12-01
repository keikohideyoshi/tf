import json, math
from PySide6.QtCore import Qt,QThread,Signal
from PySide6.QtWidgets import *
from model import W,H,CATS,NAMES,fold
from routing import plan,Cancelled
from exports import export
from terrain import summary,counts
def flight_length(p,f):
 j=next((int(j) for j,k in f.items() if k=='flight'),0)
 if not j:return 0
 x,y=divmod(p[j-1],H); u,v=divmod(p[j],H); return max(abs(x-u),abs(y-v))
LABELS={'flight':'Repülés','tiltott':'Tiltott teleport','tudat':'Tudatáthelyezés'}
class Worker(QThread):
 done=Signal(object); failed=Signal(str); progress=Signal(int,float,int)
 def __init__(self,args): super().__init__(); self.args=args
 def run(self):
  try: self.done.emit(plan(*self.args[:-3],cancel=self.isInterruptionRequested,optimization=self.args[-3],progress=self.progress.emit,prefs=self.args[-2],priority=self.args[-1]))
  except Cancelled: self.failed.emit('Megszakítva')
  except Exception as e: self.failed.emit(str(e))
class Picker(QDialog):
 def __init__(self,world,keys,parent):
  super().__init__(parent); self.setWindowTitle('Objektumok kiválasztása'); self.resize(500,600); l=QVBoxLayout(self); q=QLineEdit(); q.setPlaceholderText('Név / #azonosító'); l.addWidget(q); self.tree=QTreeWidget(); self.tree.setHeaderHidden(True); l.addWidget(self.tree); self.nodes={}
  for a,n in CATS.items():
   p=QTreeWidgetItem(self.tree,[n+' (teljes kategória)']); self.nodes[a,None]=p; p.setCheckState(0,Qt.CheckState.Checked if (a,None) in keys else Qt.CheckState.Unchecked)
   for (c,b),name in sorted(world.names.items(),key=lambda t:fold(t[1])):
    if c==a:
     i=QTreeWidgetItem(p,[f'{name} (#{b})']); self.nodes[a,b]=i; i.setCheckState(0,Qt.CheckState.Checked if (a,b) in keys else Qt.CheckState.Unchecked)
  def search(s):
   for a in CATS:
    p=self.nodes[a,None]; hit=fold(s) in fold(p.text(0)); anyhit=False
    for j in range(p.childCount()):
     i=p.child(j); show=hit or fold(s) in fold(i.text(0)); i.setHidden(not show); anyhit|=show
    p.setHidden(not(hit or anyhit)); p.setExpanded(bool(s))
  q.textChanged.connect(search); b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); b.accepted.connect(self.accept); b.rejected.connect(self.reject); l.addWidget(b)
 def keys(self): return {k for k,i in self.nodes.items() if i.checkState(0)==Qt.CheckState.Checked}
class RoutePanel(QWidget):
 def __init__(self,window):
  super().__init__(); self.w=window; self.m=window.m; self.worker=None; self.routes=[]; self.keys=[set(),set()]; l=QVBoxLayout(self); self.mode=QComboBox(); self.mode.addItems(['Rögzített végpont (A → B)','Szabad végpont (A → ?)']); l.addWidget(self.mode); self.coords=[]; self.groups=[]
  for label in ['Kiindulási mező','Érkezési mező']:
   g=QGroupBox(label); h=QHBoxLayout(g); pair=[]
   for maxv,val in [(W-1,420),(H-1,64)]:
    s=QSpinBox(); s.setRange(0,maxv); s.setValue(val); h.addWidget(s); pair.append(s)
   self.coords.append(pair); self.groups.append(g); l.addWidget(g)
  self.mode.currentIndexChanged.connect(lambda i:self.groups[1].setVisible(i==0)); l.addWidget(QLabel('Maximális gyalogos lépésszám')); self.limit=QSpinBox(); self.limit.setRange(0,1000); self.limit.setValue(14); l.addWidget(self.limit); self.labels=[]
  for i,n in enumerate(['Útba ejtendő objektumok','Elkerülendő objektumok']):
   b=QPushButton(n); b.clicked.connect(lambda checked=False,i=i:self.pick(i)); l.addWidget(b); label=QLabel(); label.setWordWrap(True); self.labels.append(label); l.addWidget(label)
  self.sea=QCheckBox('Mozgás tengeren'); self.unknown=QCheckBox('Felderítetlen mezők'); self.strict=QCheckBox('Szigorú elkerülés'); self.numbers=QCheckBox('Lépések sorszámozása'); self.numbers.toggled.connect(self.numbering)
  for c in [self.sea,self.unknown,self.strict,self.numbers]: l.addWidget(c)
  self.marker_size=QSpinBox(); self.marker_size.setRange(16,36); self.marker_size.setValue(26); self.marker_size.setSuffix(' px'); l.addWidget(QLabel('Útvonaljelölők maximális mérete')); l.addWidget(self.marker_size); self.marker_size.valueChanged.connect(self.marker_changed)
  self.flight=QCheckBox('Repülés / jokonbia ág'); l.addWidget(self.flight); l.addWidget(QLabel('Maximális repülési távolság')); self.flightdist=QSpinBox(); self.flightdist.setRange(1, max(W,H)-1); self.flightdist.setValue(8); self.flightdist.setEnabled(False); self.flight.toggled.connect(self.flightdist.setEnabled); l.addWidget(self.flightdist)
  self.teleports=[]
  for name,default in [('Tiltott teleport',100),('Tudatáthelyezés',200)]:
   g=QGroupBox(name); form=QFormLayout(g); count=QSpinBox(); count.setRange(0,2); radius=QSpinBox(); radius.setRange(1,1000); radius.setValue(default); cross=QCheckBox('Területváltás engedélyezése'); form.addRow('Alkalmak',count); form.addRow('Hatótáv',radius); form.addRow(cross); radius.setEnabled(False); cross.setEnabled(False); count.valueChanged.connect(lambda v,r=radius,c=cross:(r.setEnabled(v>0),c.setEnabled(v>0))); self.teleports.append((count,radius,cross)); l.addWidget(g)
  self.optimization=QComboBox(); self.optimization.addItems(["Gyors keresés","Alapos keresés","Maximális optimalizálás"]); self.optimization.setCurrentIndex(1); l.addWidget(QLabel("Szabad végpontú optimalizálás")); l.addWidget(self.optimization); self.mode.currentIndexChanged.connect(lambda i:self.optimization.setEnabled(i==1)); self.optimization.setEnabled(self.mode.currentIndex()==1)
  self.prefs={}; self.priority='objects'; self.result_prefs={}; self.result_priority='objects'
  self.terrain_button=QPushButton('Tereppreferenciák…'); self.terrain_button.clicked.connect(self.edit_terrain); l.addWidget(self.terrain_button)
  self.go=QPushButton('Útvonal tervezése'); self.go.clicked.connect(self.run); l.addWidget(self.go); self.stop=QPushButton('Befejezés / eddigi eredmény'); self.stop.setEnabled(False); self.stop.clicked.connect(self.cancel); l.addWidget(self.stop); self.status=QLabel(); self.status.setWordWrap(True); l.addWidget(self.status)
  for n,f in [('Útvonal mentése',self.save),('Útvonal betöltése',self.load),('Útvonal törlése',self.clear),('Exportálás (CSV / XLSX / TXT)',self.export_routes),('Útvonal képernyőre igazítása',self.fit_route)]:
   b=QPushButton(n); b.clicked.connect(f); l.addWidget(b)
  l.addStretch(); self.dock=QDockWidget('Útvonaljavaslatok',window); panel=QWidget(); v=QVBoxLayout(panel); self.list=QListWidget(); self.details=QListWidget(); self.splitter=QSplitter(Qt.Orientation.Vertical); self.splitter.setChildrenCollapsible(False); self.splitter.setHandleWidth(7); self.splitter.addWidget(self.list); self.splitter.addWidget(self.details); self.splitter.setSizes([110,220]); v.addWidget(self.splitter); self.splitter.splitterMoved.connect(lambda *_:self.w.settings.setValue("route_splitter",self.splitter.saveState())); self.dock.setWidget(panel); window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea,self.dock); self.dock.hide(); self.list.currentRowChanged.connect(self.showroute); self.details.itemDoubleClicked.connect(lambda i:self.m.jump(*i.data(Qt.ItemDataRole.UserRole))); self.restore(); self.labels_update()
 def edit_terrain(self):
  d=QDialog(self); d.setWindowTitle('Tereppreferenciák'); d.resize(540,650); l=QVBoxLayout(d); priority=QComboBox(); priority.addItems(['Objektumok elsőbbsége','Tereptípusok elsőbbsége']); priority.setCurrentIndex(self.priority=='terrain'); l.addWidget(priority)
  scroll=QScrollArea(); scroll.setWidgetResizable(True); panel=QWidget(); form=QFormLayout(panel); boxes={}; values=[0,1,-1,-2]
  for i,name in enumerate(NAMES):
   if i==15:continue
   c=QComboBox(); c.addItems(['Semleges','Előnyben részesítendő','Kerülendő','Tiltott']); c.setCurrentIndex(values.index(self.prefs.get(i,0))); form.addRow(name,c); boxes[i]=c
  scroll.setWidget(panel); l.addWidget(scroll); reset=QPushButton('Alapértékek'); reset.clicked.connect(lambda:[c.setCurrentIndex(0) for c in boxes.values()]); l.addWidget(reset)
  buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject); l.addWidget(buttons)
  if d.exec():
   self.prefs={i:values[c.currentIndex()] for i,c in boxes.items() if c.currentIndex()}; self.priority='terrain' if priority.currentIndex() else 'objects'; self.persist()
 def fit_route(self):
  if not self.m.route: return
  from PySide6.QtCore import QPointF
  pts=[divmod(k,H) for k in self.m.route]; xs,ys=zip(*pts)
  self.m.center=QPointF((min(xs)+max(xs)+1)/2,(min(ys)+max(ys)+1)/2)
  self.m.scale=min(160,max(.3,min((self.m.width()-62)/(max(xs)-min(xs)+3),(self.m.height()-46)/(max(ys)-min(ys)+3))))
  self.m.refresh()
 def export_routes(self):
  if not self.routes: return
  scope,ok=QInputDialog.getItem(self,'Exportálás','Útvonalak',['Kiválasztott útvonal','Összes útvonal'],0,False)
  if not ok: return
  i=self.list.currentRow(); routes=self.routes if scope.startswith('Összes') else self.routes[i:i+1] if i>=0 else []
  if not routes: return
  path,fmt=QFileDialog.getSaveFileName(self,'Exportálás','TF_Atlas_utvonal','CSV (*.csv);;Excel (*.xlsx);;Szöveg (*.txt)')
  if not path: return
  ext=fmt.split('*.')[-1].rstrip(')')
  if not path.lower().endswith('.'+ext): path+='.'+ext
  try: export(path,routes,self.m.world,self.result_priority,self.result_prefs); self.status.setText('Exportálva: '+path)
  except Exception as e: QMessageBox.warning(self,'Exportálási hiba',str(e))
 def marker_changed(self,v):
  self.m.marker_size=v; self.m.update(); self.w.settings.setValue("route_marker_size",v)
 def numbering(self,v): self.m.route_numbers=v; self.m.update()
 def labels_update(self):
  for keys,label in zip(self.keys,self.labels): label.setText(', '.join(CATS[a] if b is None else self.m.world.names.get((a,b),f'#{b}') for a,b in sorted(keys,key=lambda k:(k[0],k[1] or -1))) or 'Nincs kiválasztva')
 def pick(self,i):
  d=Picker(self.m.world,self.keys[i],self)
  if d.exec(): self.keys[i]=d.keys(); self.labels_update(); self.persist()
 def setpoint(self,i,x,y): self.coords[i][0].setValue(x); self.coords[i][1].setValue(y)
 def teleport_config(self): return [(c.value(),r.value(),t.isChecked()) for c,r,t in self.teleports]
 def persist(self):
  self.w.settings.setValue('route_config',json.dumps(dict(prefs=self.prefs,priority=self.priority,optimization=self.optimization.currentIndex(),teleports=self.teleport_config(),flight=self.flight.isChecked(),flightdist=self.flightdist.value(),mode=self.mode.currentIndex(),limit=self.limit.value(),coords=[[s.value() for s in p] for p in self.coords],keys=[list(k) for k in self.keys],flags=[c.isChecked() for c in [self.sea,self.unknown,self.strict,self.numbers]])))
 def restore(self):
  self.marker_size.setValue(self.w.settings.value('route_marker_size',26,type=int)); self.m.marker_size=self.marker_size.value()
  state=self.w.settings.value('route_splitter')
  if state is not None: self.splitter.restoreState(state)
  try:
   d=json.loads(self.w.settings.value('route_config','{}')); self.prefs={int(k):v for k,v in d.get('prefs',{}).items()}; self.priority=d.get('priority','objects'); self.optimization.setCurrentIndex(d.get('optimization',1)); self.mode.setCurrentIndex(d['mode']); self.limit.setValue(d['limit']); self.keys=[set(map(tuple,k)) for k in d['keys']]
   self.flight.setChecked(d.get('flight',False)); self.flightdist.setValue(d.get('flightdist',8))
   for (c,r,t),(n,rad,cross) in zip(self.teleports,d.get('teleports',[])): c.setValue(n); r.setValue(rad); t.setChecked(cross)
   for i,p in enumerate(d['coords']): self.setpoint(i,*p)
   for c,v in zip([self.sea,self.unknown,self.strict,self.numbers],d['flags']): c.setChecked(v)
  except (KeyError,ValueError,TypeError): pass
 def run(self):
  if self.worker: return
  self.persist(); self.clear(); self.result_prefs=dict(self.prefs); self.result_priority=self.priority; a,b=[p[0].value()*H+p[1].value() for p in self.coords]; self.worker=Worker((self.m.world,a,b if self.mode.currentIndex()==0 else None,self.limit.value(),*map(set,self.keys),self.sea.isChecked(),self.unknown.isChecked(),self.strict.isChecked(),self.flightdist.value() if self.flight.isChecked() else 0,self.teleport_config(),("fast","deep","max")[self.optimization.currentIndex()],self.result_prefs,self.result_priority)); self.worker.done.connect(self.finished); self.worker.progress.connect(lambda n,t,k:self.status.setText(f"Optimalizálás: {n} objektum | {t:.1f} mp | {k} folyamat")); self.worker.failed.connect(self.error); self.worker.finished.connect(self.cleanup); self.go.setEnabled(False); self.stop.setEnabled(True); self.status.setText('Útvonal számítása…'); self.worker.start()
 def cancel(self):
  if self.worker: self.worker.requestInterruption()
 def cleanup(self): self.worker.deleteLater(); self.worker=None; self.go.setEnabled(True); self.stop.setEnabled(False)
 def error(self,s): self.status.setText(s)
 def finished(self,r):
  self.routes=r; self.list.clear(); self.status.setText('Válassz útvonalat.' if r else 'Nincs szabályos útvonal a megadott feltételekkel.'); self.dock.setVisible(bool(r))
  for n,p,a,b,f in r: self.list.addItem(f'{n} | {len(p)-1-len(f)} gyalogos | {flight_length(p,f)} repült | {list(f.values()).count("tiltott")} TT | {list(f.values()).count("tudat")} TA | {a} kívánt | {b} kerülendő | cél: {divmod(p[-1],H)} | kedvező/kerülendő terep: {counts(self.m.world,p,self.result_prefs)}')
  if r: self.list.setCurrentRow(0)
 def showroute(self,i):
  if not 0<=i<len(self.routes): return
  n,p,a,b,f=self.routes[i]; self.m.route=p; self.m.moves=f; self.m.update(); self.details.clear()
  for j,k in enumerate(p):
   x,y=divmod(k,H); objs=self.m.world.objects.get(k,[]); item=QListWidgetItem(f'{j}. '+(LABELS[f[str(j)]]+' → ' if str(j) in f else '')+f'{x},{y} | {NAMES[self.m.world.terrain[k]]} | '+', '.join(n for a,b,n in objs)); item.setData(Qt.ItemDataRole.UserRole,(x,y)); self.details.addItem(item)
  self.status.setText(summary(self.m.world,p)); self.m.jump(*divmod(p[0],H))
 def clear(self): self.routes=[]; self.list.clear(); self.details.clear(); self.m.route=[]; self.m.moves={}; self.m.update(); self.dock.hide()
 def save(self):
  if not self.routes: return
  f,_=QFileDialog.getSaveFileName(self,'Útvonal mentése','','JSON (*.json)')
  if f:
   try:
    with open(f,'w',encoding='utf8') as out: json.dump(dict(routes=self.routes,prefs=self.result_prefs,priority=self.result_priority),out,ensure_ascii=False)
   except OSError as e: self.error(str(e))
 def load(self):
  if self.worker: return
  f,_=QFileDialog.getOpenFileName(self,'Útvonal betöltése','','JSON (*.json)')
  if f:
   try:
    with open(f,encoding='utf8') as inp: r=json.load(inp)
    self.result_prefs={}; self.result_priority='objects'
    if isinstance(r,dict): self.result_prefs={int(k):v for k,v in r.get('prefs',{}).items()}; self.result_priority=r.get('priority','objects'); r=r['routes']
    r=[[*row,-1] if len(row)==4 else row for row in r]
    r=[(n,p,a,b,({} if f<0 else {str(f):'flight'}) if isinstance(f,int) else f) for n,p,a,b,f in r]
    for n,p,a,b,f in r:
     if not p or not isinstance(f,dict) or any(not k.isdigit() or not 1<=int(k)<len(p) or v not in LABELS for k,v in f.items()) or any(type(k)!=int or not 0<=k<W*H or self.m.world.terrain[k]==15 for k in p): raise ValueError('Érvénytelen útvonal')
     for j,(k,t) in enumerate(zip(p,p[1:]),1):
      x,y=divmod(k,H); u,v=divmod(t,H); dx,dy=u-x,v-y; d=max(abs(dx),abs(dy))
      if str(j) not in f and d!=1: raise ValueError('Érvénytelen gyalogos lépés')
      if f.get(str(j))=='flight':
       if not d or (dx and dy and abs(dx)!=abs(dy)): raise ValueError('Érvénytelen repülés')
       if any(self.m.world.terrain[(x+dx*i//d)*H+y+dy*i//d]==15 for i in range(1,d+1)): raise ValueError('Létsíkhatárt keresztező repülés')
    self.finished(r); self.status.setText('Mentett útvonal; a találatszámok a mentéskori adatok.')
   except Exception as e: self.error(str(e))
