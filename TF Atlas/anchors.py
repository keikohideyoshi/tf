import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import *
from model import W,H

class Anchors(QDialog):
 def __init__(self,window,point=None):
  super().__init__(window); self.w=window; self.setWindowTitle('Horgonypontok – Saját helyszínek'); self.resize(620,460)
  layout=QVBoxLayout(self); self.table=QTableWidget(0,3); self.table.setHorizontalHeaderLabels(['Elnevezés','X','Y']); self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch); self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection); self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers); layout.addWidget(self.table)
  form=QFormLayout(); self.name=QLineEdit(); self.x=QSpinBox(); self.x.setRange(0,W-1); self.y=QSpinBox(); self.y.setRange(0,H-1); form.addRow('Elnevezés',self.name); form.addRow('X',self.x); form.addRow('Y',self.y); layout.addLayout(form)
  for actions in [[('Hozzáadás',self.add),('Módosítás',self.edit),('Törlés',self.remove)],[('Ugrás',self.jump),('Kiindulási mező',lambda:self.route(0)),('Érkezési mező',lambda:self.route(1))]]:
   row=QHBoxLayout(); layout.addLayout(row)
   for label,fn in actions:
    b=QPushButton(label); row.addWidget(b); b.clicked.connect(fn)
  show=QCheckBox('Horgonypontok megjelenítése a térképen'); show.setChecked(window.m.show_anchors); show.toggled.connect(self.toggle); layout.addWidget(show)
  close=QPushButton('Bezárás'); close.clicked.connect(self.accept); layout.addWidget(close)
  self.table.itemSelectionChanged.connect(self.select); self.table.cellDoubleClicked.connect(lambda *_:self.jump()); self.reload(); self.x.setValue((point or window.m.sel or (0,0))[0]); self.y.setValue((point or window.m.sel or (0,0))[1]); self.name.setFocus()
 def reload(self):
  self.table.setSortingEnabled(False); self.table.setRowCount(0)
  for i,(name,x,y) in enumerate(self.w.m.anchors):
   r=self.table.rowCount(); self.table.insertRow(r)
   for c,v in enumerate((name,x,y)):
    item=QTableWidgetItem(); item.setData(Qt.ItemDataRole.DisplayRole,v); item.setData(Qt.ItemDataRole.UserRole,i); self.table.setItem(r,c,item)
  self.table.setSortingEnabled(True)
 def index(self):
  r=self.table.currentRow(); item=self.table.item(r,0); return item.data(Qt.ItemDataRole.UserRole) if item else None
 def select(self):
  i=self.index()
  if i is not None and i<len(self.w.m.anchors):
   n,x,y=self.w.m.anchors[i]; self.name.setText(n); self.x.setValue(x); self.y.setValue(y)
 def save(self):
  self.w.settings.setValue('anchors_json',json.dumps(self.w.m.anchors,ensure_ascii=False)); self.w.settings.sync(); self.w.m.update(); self.reload()
 def value(self):
  n=self.name.text().strip()
  if not n: QMessageBox.warning(self,'Horgonypont','Adj meg elnevezést!'); return None
  return (n,self.x.value(),self.y.value())
 def add(self):
  v=self.value()
  if v: self.w.m.anchors.append(v); self.save(); self.name.clear()
 def edit(self):
  i=self.index()
  if i is not None:
   v=self.value()
   if v: self.w.m.anchors[i]=v; self.save()
 def remove(self):
  i=self.index()
  if i is not None and QMessageBox.question(self,'Törlés','Törlöd a kiválasztott horgonypontot?')==QMessageBox.StandardButton.Yes: self.w.m.anchors.pop(i); self.save()
 def jump(self):
  i=self.index()
  if i is not None: self.w.m.jump(*self.w.m.anchors[i][1:]); self.accept()
 def route(self,kind):
  i=self.index()
  if i is not None: self.w.m.routepoint.emit(kind,*self.w.m.anchors[i][1:]); self.accept()
 def toggle(self,v):
  self.w.m.show_anchors=v; self.w.settings.setValue('show_anchors',v); self.w.m.update()
