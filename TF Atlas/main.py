import sys, math, unicodedata, json
from anchors import Anchors
from pathlib import Path
from PySide6.QtCore import Qt,QRectF,QPointF,Signal,QSettings,QSize,QThread
from PySide6.QtGui import QPainter,QPixmap,QColor,QPen,QImage,QIcon,QFont
from PySide6.QtWidgets import *
from routeui import RoutePanel
from updater import download
class UpdateWorker(QThread):
 done=Signal(object,bool); failed=Signal(str)
 def run(self):
  try: self.done.emit(*download(self.path))
  except Exception as e: self.failed.emit(str(e))
from model import World,W,H,NAMES,CATS,fold
ROOT=Path(__file__).resolve().parent
class Map(QWidget):
 anchorpoint=Signal(int,int); routepoint=Signal(int,int,int); selected=Signal(int,int); hovered=Signal(int,int); changed=Signal()
 def __init__(self,world):
  super().__init__(); self.setMouseTracking(True); self.setMinimumSize(300,240); self.tiles=[QPixmap(str(ROOT/'tiles'/f'{i:02}.png')) for i in range(22)]; self.colors=[p.toImage().scaled(1,1,Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation).pixelColor(0,0) for p in self.tiles]; self.enabled=set(range(1,18)); self.only=set(); self.hits=set(); self.icons=[QPixmap(str(ROOT/"icons"/f"{i:02}.png")) for i in range(1,18)]; self.scale=18.; self.center=QPointF(420,64); self.route=[]; self.moves={}; self.route_numbers=False; self.marker_size=26; self.sel=None; self.grid=True; self.drag=None; self.anchors=[]; self.show_anchors=True; self.setworld(world)
 def setworld(self,w):
  self.world=w; self.hits=set(); self.only=set(); self.rebuild_overview(); self.update(); self.changed.emit()
 def rebuild_overview(self):
  w=self.world; self.overview=QImage(W,H,QImage.Format.Format_RGB32)
  for x in range(W):
   for y in range(H): self.overview.setPixelColor(x,y,self.colors[w.terrain[x*H+y]])
 def origin(self): return QPointF((self.width()+42)/2,(self.height()+26)/2)-self.center*self.scale
 def at(self,p): return (p-self.origin())/self.scale
 def clamp(self): self.center=QPointF(max(0,min(W,self.center.x())),max(0,min(H,self.center.y())))
 def refresh(self): self.clamp(); self.update(); self.changed.emit()
 def jump(self,x,y): self.center=QPointF(x+.5,y+.5); self.sel=(x,y); self.selected.emit(x,y); self.refresh()
 def fit(self): self.scale=min((self.width()-42)/W,(self.height()-26)/H); self.center=QPointF(W/2,H/2); self.refresh()
 def zoom(self,f,p=None):
  p=p if p is not None else QPointF((self.width()+42)/2,(self.height()+26)/2); a=self.at(p); self.scale=max(.3,min(160,self.scale*f)); self.center=a-(p-QPointF((self.width()+42)/2,(self.height()+26)/2))/self.scale; self.refresh()
 def paintEvent(self,e):
  p=QPainter(self); p.fillRect(self.rect(),QColor('#0c1118')); o=self.origin(); s=self.scale
  if s<5: p.drawImage(QRectF(o.x(),o.y(),W*s,H*s),self.overview)
  else:
   p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,True)
   x0=max(0,int(-o.x()/s)); x1=min(W,math.ceil((self.width()-o.x())/s)); y0=max(0,int(-o.y()/s)); y1=min(H,math.ceil((self.height()-o.y())/s))
   for x in range(x0,x1):
    for y in range(y0,y1):
     rect=QRectF(o.x()+x*s,o.y()+y*s,s,s); tile=self.tiles[self.world.terrain[x*H+y]]; p.drawPixmap(rect,tile,QRectF(tile.rect()))
     if self.grid: p.setPen(QPen(QColor(0,0,0,65),.5)); p.drawRect(rect)
  p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,False)
  icon_rects=[]
  if s>=12:
   for x in range(max(0,math.floor((42-o.x())/s)),min(W,math.ceil((self.width()-o.x())/s))):
    for y in range(max(0,math.floor((26-o.y())/s)),min(H,math.ceil((self.height()-o.y())/s))):
     objs=[(a,b) for a,b,n in self.world.objects.get(x*H+y,[]) if a in self.enabled and ((a,b) in self.only)]
     cats=list(dict.fromkeys(a for a,b in objs)); count=len(cats)
     if count:
      cols=math.ceil(math.sqrt(count)); size=min(32,s/cols); rows=math.ceil(count/cols)
      for i,a in enumerate(cats):
       icon=self.icons[a-1]; rect=QRectF(o.x()+x*s+(s-cols*size)/2+i%cols*size,o.y()+y*s+(s-rows*size)/2+i//cols*size,size,size); icon_rects.append((rect,icon)); p.drawPixmap(rect,icon,QRectF(icon.rect()))
  p.setPen(QPen(QColor('#f5cf69'),2))
  for x,y in self.hits:
   xx=o.x()+x*s; yy=o.y()+y*s
   if 42-s<xx<self.width() and 26-s<yy<self.height(): p.drawEllipse(QRectF(xx,yy,max(4,s),max(4,s)))
  if self.sel:
   x,y=self.sel; p.setPen(QPen(QColor('#f5d28b'),2)); p.drawRect(QRectF(o.x()+x*s,o.y()+y*s,s,s))
  if self.route:
   pts=[QPointF(o.x()+(x+.5)*s,o.y()+(y+.5)*s) for x,y in map(lambda k:divmod(k,H),self.route)]
   p.setPen(QPen(QColor('#17212a'),5));
   for a,b in zip(pts,pts[1:]): p.drawLine(a,b)
   for i,(a,b) in enumerate(zip(pts,pts[1:]),1):
    kind=self.moves.get(str(i),'walk'); pen=QPen(QColor({'flight':'#8bd8ff','tiltott':'#c5a0ff','tudat':'#72e1cb','walk':'#f5cf69'}[kind]),3); pen.setStyle(Qt.PenStyle.DashLine if kind!='walk' else Qt.PenStyle.SolidLine); p.setPen(pen); p.drawLine(a,b)
   for point,color in [(pts[0],'#56cf99'),(pts[-1],'#e8b85f')]:
    p.setBrush(QColor(color)); p.drawEllipse(point,5,5)
   p.setBrush(Qt.BrushStyle.NoBrush)
   # Objects are painted above route lines and endpoint dots.
   for rect,icon in icon_rects: p.drawPixmap(rect,icon,QRectF(icon.rect()))
   if self.route_numbers and s>=15:
    p.save(); p.setRenderHint(QPainter.RenderHint.Antialiasing,True)
    occupied=[r for r,_ in icon_rects]; bounds=QRectF(42,26,self.width()-42,self.height()-26)
    groups={}
    for i,point in enumerate(pts): groups.setdefault(self.route[i],[]).append(i)
    colors={'walk':'#f5cf69','flight':'#8bd8ff','tiltott':'#c5a0ff','tudat':'#72e1cb'}
    for cell,indices in groups.items():
     point=pts[indices[0]]
     if not bounds.adjusted(-s,-s,s,s).contains(point):continue
     for i in indices:
      label=str(i); placed=False
      for diameter in range(int(min(self.marker_size,max(16,s*.45))),15,-2):
       font=QFont(p.font()); font.setBold(True); font.setPixelSize(max(10,int(diameter*.58))); p.setFont(font)
       width=max(diameter,p.fontMetrics().horizontalAdvance(label)+8)
       for dx,dy in [(1,-1),(-1,-1),(1,1),(-1,1),(0,-1),(0,1),(1,0),(-1,0)]:
        for offset in (max(0,s/2-diameter/2-1),s/2+diameter/2+2):
         rect=QRectF(point.x()+dx*offset-width/2,point.y()+dy*offset-diameter/2,width,diameter)
         if not bounds.contains(rect) or any(rect.adjusted(-2,-2,2,2).intersects(r) for r in occupied):continue
         p.setPen(QPen(QColor('#56cf99' if i==0 else colors[self.moves.get(str(i),'walk')]),2)); p.setBrush(QColor('#151c25')); p.drawRoundedRect(rect,diameter/2,diameter/2); p.setPen(QColor('white')); p.drawText(rect,Qt.AlignmentFlag.AlignCenter,label); occupied.append(rect); placed=True; break
        if placed:break
       if placed:break
    p.restore()
  if self.show_anchors:
   p.save(); p.setClipRect(QRectF(42,26,self.width()-42,self.height()-26)); p.setRenderHint(QPainter.RenderHint.Antialiasing,True)
   for name,x,y in self.anchors:
    pt=QPointF(o.x()+(x+.5)*s,o.y()+(y+.5)*s)
    if not QRectF(42,26,self.width()-42,self.height()-26).contains(pt): continue
    p.setPen(QPen(QColor('#e2c48c'),2)); p.setBrush(QColor('#19222b')); p.drawEllipse(pt,8,8); p.setPen(QColor('#e2c48c')); p.drawText(QRectF(pt.x()-8,pt.y()-8,16,16),Qt.AlignmentFlag.AlignCenter,'⚓')
    if s>=24:
     width=p.fontMetrics().horizontalAdvance(name)+12; r=QRectF(pt.x()-width/2,pt.y()+10,width,20); p.fillRect(r,QColor('#151c25')); p.drawText(r,Qt.AlignmentFlag.AlignCenter,name)
   p.restore()
  p.fillRect(0,0,self.width(),26,QColor('#202b38')); p.fillRect(0,0,42,self.height(),QColor('#202b38'))
  step=next((v for v in (1,2,5,10,20,50,100,200,500) if v*s>=40),500)
  for axis in (0,1):
   start=o.x() if axis==0 else o.y(); limit=self.width() if axis==0 else self.height(); edge=42 if axis==0 else 26
   for v in range(0,W if axis==0 else H):
    pos=start+(v+.5)*s
    if pos<edge+12 or pos>limit-12: continue
    selected=self.sel and self.sel[axis]==v
    if v%step and not selected: continue
    p.setPen(QColor('#f5d28b' if selected else '#cbd5df'))
    if axis==0: p.drawText(QRectF(pos-20,0,40,24),Qt.AlignmentFlag.AlignCenter,str(v))
    else: p.drawText(QRectF(0,pos-10,40,20),Qt.AlignmentFlag.AlignCenter,str(v))
  p.setPen(QColor('#e0bb82')); p.drawText(QRectF(0,0,42,26),Qt.AlignmentFlag.AlignCenter,'Y / X')
 def wheelEvent(self,e): self.zoom(1.2**(e.angleDelta().y()/120),e.position())
 def mousePressEvent(self,e):
  if e.button()==Qt.MouseButton.RightButton and e.position().x()>=42 and e.position().y()>=26:
   a=self.at(e.position()); x,y=math.floor(a.x()),math.floor(a.y())
   if 0<=x<W and 0<=y<H:
    menu=QMenu(self); start=menu.addAction('Kiindulási mező'); end=menu.addAction('Érkezési mező'); anchor=menu.addAction('Horgonypont hozzáadása'); chosen=menu.exec(e.globalPosition().toPoint())
    if chosen==anchor: self.anchorpoint.emit(x,y)
    if chosen in (start,end): self.routepoint.emit(0 if chosen==start else 1,x,y)
  if e.button()==Qt.MouseButton.LeftButton and e.position().x()>=42 and e.position().y()>=26: self.drag=(e.position(),QPointF(self.center)); self.setCursor(Qt.CursorShape.ClosedHandCursor)
 def mouseMoveEvent(self,e):
  if self.drag: self.center=self.drag[1]-(e.position()-self.drag[0])/self.scale; self.refresh()
  a=self.at(e.position()); x,y=math.floor(a.x()),math.floor(a.y()); self.hovered.emit(x,y)
  if not self.drag and 0<=x<W and 0<=y<H and e.position().x()>=42 and e.position().y()>=26:
   self.setToolTip('\n'.join([f'{x}, {y} – {NAMES[self.world.terrain[x*H+y]]}']+[n for a,b,n in self.world.objects.get(x*H+y,[]) if a in self.enabled and ((a,b) in self.only)]))
  else: self.setToolTip('')
 def mouseReleaseEvent(self,e):
  if self.drag:
   if (e.position()-self.drag[0]).manhattanLength()<5:
    a=self.at(e.position()); x,y=math.floor(a.x()),math.floor(a.y())
    if 0<=x<W and 0<=y<H: self.sel=(x,y); self.selected.emit(x,y)
   self.drag=None; self.unsetCursor(); self.refresh()
class Mini(QWidget):
 def __init__(self,m): super().__init__(); self.m=m; self.setMinimumHeight(85); self.setMaximumHeight(110); m.changed.connect(self.update)
 def area(self):
  s=min(self.width()/W,self.height()/H); return QRectF((self.width()-W*s)/2,(self.height()-H*s)/2,W*s,H*s)
 def paintEvent(self,e):
  p=QPainter(self); p.fillRect(self.rect(),QColor('#101720')); r=self.area(); p.drawImage(r,self.m.overview); s=r.width()/W; a=self.m.at(QPointF(0,0)); p.setPen(QPen(QColor('#f5d28b'),1.5)); p.drawRect(QRectF(r.x()+a.x()*s,r.y()+a.y()*s,self.m.width()/self.m.scale*s,self.m.height()/self.m.scale*s).intersected(r))
 def mousePressEvent(self,e):
  r=self.area(); a=e.position(); self.m.center=QPointF((a.x()-r.x())/r.width()*W,(a.y()-r.y())/r.height()*H); self.m.refresh()
class Window(QMainWindow):
 def __init__(self):
  super().__init__(); self.setWindowTitle('TF Atlas 0.7.2 – Personal Locations Update'); self.resize(1400,850); self.update_worker=None; self.cache=Path.home()/'.local/share/TFAtlas/map.zip'; self.m=Map(World(self.cache if self.cache.exists() else ROOT/'data/map.dat')); self.setCentralWidget(self.m)
  bar=QToolBar(); bar.setMovable(False); self.addToolBar(bar)
  def act(n,f): a=bar.addAction(n); a.triggered.connect(f); return a
  act('Betöltés',self.load); self.update_action=act('Térkép frissítése',self.update_map); bar.addSeparator(); act('Teljes térkép',self.m.fit); act('Nagyítás +',lambda:self.m.zoom(1.25)); act('Kicsinyítés −',lambda:self.m.zoom(.8)); a=act('Rács',self.toggle); a.setCheckable(True); a.setChecked(True); bar.addSeparator()
  self.x=QSpinBox(); self.x.setRange(0,W-1); self.x.setValue(420); self.y=QSpinBox(); self.y.setRange(0,H-1); self.y.setValue(64)
  for label,widget in [(' X: ',self.x),(' Y: ',self.y)]: bar.addWidget(QLabel(label)); bar.addWidget(widget)
  act('Ugrás',lambda:self.m.jump(self.x.value(),self.y.value()))
  left=QDockWidget('Objektumok és útvonaltervezés',self); tabs=QTabWidget(); filters=QWidget(); fl=QVBoxLayout(filters); self.settings=QSettings('TF','Atlas'); self.query=QLineEdit(); self.query.setPlaceholderText('Név / #azonosító; több: ;'); fl.addWidget(self.query); self.tree=QTreeWidget(); self.tree.setHeaderHidden(True); fl.addWidget(self.tree); self.results=QListWidget(); fl.addWidget(QLabel('Találatok (max. 2000 a listában)')); fl.addWidget(self.results); self.count=QLabel(); fl.addWidget(self.count); self.restrict=QCheckBox('Csak a keresett objektumok'); fl.addWidget(self.restrict); buttons=QHBoxLayout(); fl.addLayout(buttons)
  for name,value in [('Mind',True),('Egyik sem',False)]:
   b=QPushButton(name); buttons.addWidget(b); b.clicked.connect(lambda checked=False,v=value:self.setall(v))
  tabs.addTab(filters,'Objektumok'); self.populate(); self.tree.itemChanged.connect(self.filter); self.query.textChanged.connect(self.filter); self.restrict.toggled.connect(self.filter); self.results.itemDoubleClicked.connect(lambda item:self.m.jump(*item.data(Qt.ItemDataRole.UserRole))); self.filter(); left.setWidget(tabs); self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,left)
  right=QDockWidget('Mezőinformációk',self); panel=QWidget(); lay=QVBoxLayout(panel); self.info=QLabel('Válassz egy mezőt'); self.info.setWordWrap(True); lay.addWidget(self.info); self.objects=QListWidget(); self.objects.setIconSize(QSize(32,32)); lay.addWidget(self.objects); lay.addWidget(QLabel('Áttekintő térkép')); lay.addWidget(Mini(self.m)); right.setWidget(panel); self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,right); self.resizeDocks([left,right],[235,280],Qt.Orientation.Horizontal)
  self.side_docks=[left,right]; self.side_widths=[235,280]
  for i,dock in enumerate(self.side_docks):
   dock.setObjectName(['leftPanel','rightPanel'][i]); dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
   title=QWidget(); h=QHBoxLayout(title); h.setContentsMargins(5,2,5,2); h.addWidget(QLabel(dock.windowTitle())); h.addStretch(); hide=QPushButton('‹' if i==0 else '›'); hide.setToolTip('Panel elrejtése'); hide.clicked.connect(lambda checked=False,i=i:self.hide_side(i)); h.addWidget(hide); dock.setTitleBarWidget(title)
   action=act('Bal panel' if i==0 else 'Jobb panel',lambda checked=False,i=i:self.toggle_side(i)); action.setCheckable(True); action.setChecked(True); dock.visibilityChanged.connect(action.setChecked)
   self.side_widths[i]=int(self.settings.value(f'panel_width_{i}',self.side_widths[i])); dock.setVisible(self.settings.value(f'panel_visible_{i}',True,type=bool))
  bar.addSeparator(); style=QComboBox(); style.addItems(["Klasszikus","Fantasy"]); style.setCurrentIndex(self.settings.value("tile_style",0,type=int)); bar.addWidget(style)
  def change_style(i):
   self.m.tiles=[QPixmap(str(ROOT/("fantasy_tiles" if i else "tiles")/f"{j:02}.png")) for j in range(22)]; self.m.colors=[p.toImage().scaled(1,1,Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation).pixelColor(0,0) for p in self.m.tiles]; self.settings.setValue("tile_style",i); self.m.rebuild_overview(); self.m.refresh()
  style.currentIndexChanged.connect(change_style); change_style(style.currentIndex())
  bar.addSeparator(); anchorbutton=QPushButton('Horgonypontok'); anchorbutton.setStyleSheet('QPushButton {background:#54472f;color:#e2c48c;border:1px solid #9d8454;} QPushButton:hover {background:#705d3c;}'); anchorbutton.clicked.connect(lambda:self.open_anchors()); bar.addWidget(anchorbutton)
  try:
   self.m.anchors=[(n,x,y) for n,x,y in json.loads(self.settings.value('anchors_json','[]',type=str)) if isinstance(n,str) and isinstance(x,int) and isinstance(y,int) and 0<=x<W and 0<=y<H]
  except (ValueError,TypeError): self.m.anchors=[]
  self.m.show_anchors=self.settings.value('show_anchors',True,type=bool); self.m.anchorpoint.connect(lambda x,y:self.open_anchors((x,y)))
  spacer=QWidget(); spacer.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred); bar.addWidget(spacer)
  close=QPushButton('Bezárás'); close.setStyleSheet('QPushButton {background:#853b40;color:white;} QPushButton:hover {background:#a64b50;}'); close.clicked.connect(self.close); bar.addWidget(close)
  self.resizeDocks(self.side_docks,self.side_widths,Qt.Orientation.Horizontal)
  self.routepanel=RoutePanel(self); scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(self.routepanel); tabs.addTab(scroll,'Útvonaltervező'); self.m.routepoint.connect(lambda i,x,y:(self.routepanel.setpoint(i,x,y),tabs.setCurrentWidget(scroll))); tabs.currentChanged.connect(lambda i:self.routepanel.dock.setVisible(tabs.currentWidget()==scroll and bool(self.routepanel.routes)))
  self.m.selected.connect(self.showcell); self.m.hovered.connect(lambda x,y:self.statusBar().showMessage(f'X: {x}  Y: {y} | {NAMES[self.m.world.terrain[x*H+y]]}' if 0<=x<W and 0<=y<H else 'Térképen kívül')); self.m.jump(420,64)
 def open_anchors(self,point=None):
  Anchors(self,point).exec()
 def update_map(self):
  if self.update_worker or self.routepanel.worker: return
  self.update_worker=UpdateWorker(self); self.update_worker.path=self.cache; self.update_action.setEnabled(False); self.routepanel.go.setEnabled(False); self.update_worker.done.connect(self.updated_map); self.update_worker.failed.connect(lambda e:QMessageBox.warning(self,'Frissítési hiba',e)); self.update_worker.finished.connect(self.update_finished); self.statusBar().showMessage('Térkép letöltése…'); self.update_worker.start()
 def updated_map(self,w,changed):
  self.routepanel.clear(); self.m.setworld(w); self.routepanel.labels_update(); self.populate(); self.filter(); self.m.refresh(); self.statusBar().showMessage('Térkép frissítve' if changed else 'A térkép már naprakész',10000)
 def update_finished(self):
  self.update_worker.deleteLater(); self.update_worker=None; self.update_action.setEnabled(True); self.routepanel.go.setEnabled(True)
 def hide_side(self,i):
  dock=self.side_docks[i]; self.side_widths[i]=dock.width(); dock.hide()
 def toggle_side(self,i):
  dock=self.side_docks[i]
  if not dock.isHidden(): self.hide_side(i)
  else: dock.show(); self.resizeDocks([dock],[self.side_widths[i]],Qt.Orientation.Horizontal)
 def populate(self):
  self.tree.blockSignals(True); self.tree.clear(); saved=set(self.settings.value('disabled',[],list)); self.nodes={}
  for a,name in CATS.items():
   parent=QTreeWidgetItem(self.tree,[name]); parent.setIcon(0,QIcon(self.m.icons[a-1])); parent.setFlags(parent.flags()|Qt.ItemFlag.ItemIsUserCheckable|Qt.ItemFlag.ItemIsAutoTristate)
   for (cat,b),n in sorted(self.m.world.names.items(),key=lambda kv:fold(kv[1])):
    if cat!=a: continue
    child=QTreeWidgetItem(parent,[f'{n} (#{b})']); child.setCheckState(0,Qt.CheckState.Unchecked if f'{a}:{b}' in saved else Qt.CheckState.Checked); self.nodes[a,b]=child
  self.tree.blockSignals(False)
 def setall(self,v):
  self.tree.blockSignals(True)
  for node in self.nodes.values(): node.setCheckState(0,Qt.CheckState.Checked if v else Qt.CheckState.Unchecked)
  self.tree.blockSignals(False); self.filter()
 def filter(self,*args):
  allowed={k for k,node in self.nodes.items() if node.checkState(0)==Qt.CheckState.Checked}; self.settings.setValue('disabled',[f'{a}:{b}' for a,b in self.nodes if (a,b) not in allowed]); self.m.enabled=set(range(1,18)); terms=[fold(t.strip()) for t in self.query.text().split(';') if t.strip()]; matching={k for k,n in self.m.world.names.items() if k in allowed and any(t in fold(n) or t.lstrip('#')==str(k[1]) for t in terms)}; self.m.only=matching if self.restrict.isChecked() and terms else allowed; self.m.hide_all=not self.m.only; self.results.clear(); self.m.hits=set(); total=0
  if terms:
   for idx,objs in self.m.world.objects.items():
    for a,b,n in objs:
     if (a,b) in matching:
      x,y=divmod(idx,H); self.m.hits.add((x,y)); total+=1
      if total<=2000:
       item=QListWidgetItem(f'{n} | {x},{y} | {NAMES[self.m.world.terrain[idx]]}'); item.setData(Qt.ItemDataRole.UserRole,(x,y)); self.results.addItem(item)
  self.count.setText(f'{total} találat • {len(self.m.hits)} mező'); self.m.update()
 def toggle(self,v): self.m.grid=v; self.m.update()
 def showcell(self,x,y):
  t,objs=self.m.world.cell(x,y); geo=self.m.world.geo(x,y); self.info.setText(f'{x}, {y}\n{NAMES[t]}\n'+(f'Földrajzi név: {geo}\n' if geo else '')+f'{len(objs)} objektum'); self.objects.clear(); 
  for a,b,n in objs:
   if a in CATS: self.objects.addItem(QListWidgetItem(QIcon(self.m.icons[a-1]),f'{n}  (#{b}, {CATS[a]})'))
  self.x.setValue(x); self.y.setValue(y)
 def closeEvent(self,e):
  if self.update_worker: e.ignore(); return
  for i,dock in enumerate(self.side_docks):
   self.settings.setValue(f'panel_visible_{i}',not dock.isHidden()); self.settings.setValue(f'panel_width_{i}',self.side_widths[i] if dock.isHidden() else dock.width())
  self.routepanel.persist(); self.routepanel.cancel()
  if self.routepanel.worker: self.routepanel.worker.wait()
  e.accept()
 def load(self):
  if self.routepanel.worker or self.update_worker: return
  f,_=QFileDialog.getOpenFileName(self,'Térképadatok betöltése','','Térképadatok (*.dat *.zip)')
  if f:
   try: self.routepanel.clear(); self.m.setworld(World(f)); self.routepanel.labels_update(); self.populate(); self.filter(); self.m.jump(self.x.value(),self.y.value())
   except Exception as e: QMessageBox.warning(self,'Betöltési hiba',str(e))
if __name__=='__main__':
 app=QApplication(sys.argv); app.setStyle('Fusion'); app.setStyleSheet('''QWidget {background:#151d28;color:#dce3ec;font-size:13px;} QToolBar,QDockWidget::title {background:#202b38;padding:7px;} QToolButton,QPushButton {padding:7px;border-radius:4px;background:#293747;} QToolButton:hover,QPushButton:hover {background:#3b5261;} QToolButton:checked {background:#286b60;} QListWidget,QTreeWidget,QLineEdit,QSpinBox {background:#101720;border:1px solid #344354;padding:4px;} QListWidget::item {padding:5px;} QListWidget::item:selected {background:#32665e;} QDockWidget::title {color:#e0bb82;}'''); w=Window(); w.show(); sys.exit(app.exec())
