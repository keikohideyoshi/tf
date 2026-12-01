import sys, pathlib, sqlite3, shutil, datetime as dt, math, csv, zipfile, io
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QThread,Signal,QSettings,QDate
from PySide6.QtGui import QPixmap,QCloseEvent
import pyqtgraph as pg
import pyqtgraph.exporters
from core import *
ROOT=pathlib.Path(__file__).resolve().parent
HOME=pathlib.Path.home()/'.local/share/tf-character-analyzer';HOME.mkdir(parents=True,exist_ok=True)
DB=HOME/'tf_karakterek.sqlite3'
PAGES=['Áttekintés','Szint és tapasztalat','Alaptulajdonságok','Harci és egyéb értékek','Szakértelmek','Fejlődési rekordok','Összehasonlítás','Változásnapló','Karakterkezelő','Fordulók','Exportálás','Beállítások']
STYLE='''QWidget{background:#0c111b;color:#e3edf6;font-size:14px} QFrame#panel,QTableWidget,QListWidget,QLineEdit,QComboBox,QDateEdit,QTextEdit{background:#162231;border:1px solid #304154;border-radius:7px} QPushButton{background:#21374a;border:1px solid #385365;border-radius:7px;padding:8px} QPushButton:hover{background:#245b60} QPushButton:disabled{color:#64748b} QListWidget::item{padding:10px} QListWidget::item:selected{background:#205052;color:#82e1d3} QHeaderView::section{background:#203344;color:#b9d8df;padding:8px;border:0} QTableWidget::item{padding:5px} QLabel#heading{font-size:25px;font-weight:bold;color:#70d4c5} QLabel#metric{background:#172635;border:1px solid #344b59;border-radius:10px;padding:14px;font-size:18px;color:#d6c095} QProgressBar{border:1px solid #344b59;text-align:center} QProgressBar::chunk{background:#398e85}'''
def fmt(x):return '—' if x is None else f'{x:g}' if isinstance(x,(int,float)) else str(x)
class Worker(QThread):
    progress=Signal(int,int,str);done=Signal(list)
    def __init__(self,paths):super().__init__();self.paths=paths
    def run(self):
        errors=[];c=connect(DB)
        try:
            for i,p in enumerate(self.paths):
                try:msg=ingest(c,p)
                except Exception as e:msg=f'{p.name}: {e}';errors.append(msg)
                self.progress.emit(i+1,len(self.paths),msg)
        finally:c.close();self.done.emit(errors)
class Window(QMainWindow):
    def __init__(self):
        super().__init__();self.c=connect(DB);self.settings=QSettings('TF','CharacterAnalyzer');self.worker=None;self.plots=[];self.data={};self.filtered={};self.name='';self.setWindowTitle('TF Character Analyzer 1.0 · Obsidian');self.resize(1320,850);self.setMinimumSize(900,600)
        root=QWidget();self.setCentralWidget(root);outer=QHBoxLayout(root);side=QVBoxLayout();outer.addLayout(side);brand=QLabel('TF CHARACTER\nANALYZER  /  1.0');brand.setObjectName('heading');side.addWidget(brand);self.pic=QLabel();self.pic.setFixedSize(100,100);side.addWidget(self.pic);self.characters=QComboBox();self.characters.setMinimumWidth(210);side.addWidget(self.characters);self.nav=QListWidget();self.nav.addItems(PAGES);self.nav.setFixedWidth(235);side.addWidget(self.nav,1);close=QPushButton('Bezárás');close.clicked.connect(self.close);side.addWidget(close)
        main=QVBoxLayout();outer.addLayout(main,1);bar=QHBoxLayout();main.addLayout(bar);self.period=QComboBox();self.period.addItems(['Teljes történet','Utolsó 10','Utolsó 25','Utolsó 50','Utolsó 100','Fordulóintervallum','Dátumintervallum']);bar.addWidget(self.period);self.a=QComboBox();self.b=QComboBox();bar.addWidget(self.a);bar.addWidget(self.b);self.da=QDateEdit(QDate.currentDate().addYears(-1));self.db=QDateEdit(QDate.currentDate());self.da.setCalendarPopup(True);self.db.setCalendarPopup(True);bar.addWidget(self.da);bar.addWidget(self.db);self.axis=QComboBox();self.axis.addItems(['Fordulószám','Valódi dátum']);bar.addWidget(self.axis);self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);main.addWidget(self.scroll,1);self.status=QLabel('Helyi SQLite · '+str(DB));main.addWidget(self.status);self.progress=QProgressBar();self.progress.hide();main.addWidget(self.progress)
        self.characters.currentTextChanged.connect(self.select);self.nav.currentRowChanged.connect(self.render);self.period.currentIndexChanged.connect(self.render);self.axis.currentIndexChanged.connect(self.render)
        for w in (self.a,self.b):w.currentIndexChanged.connect(self.render)
        for w in (self.da,self.db):w.dateChanged.connect(self.render)
        self.refresh();self.nav.setCurrentRow(0);self.axis.setCurrentIndex(int(self.settings.value('axis',0)));self.period.setCurrentIndex(int(self.settings.value('period',0)));self.restoreGeometry(self.settings.value('geometry',b'')) if self.settings.contains('geometry') else None;self.auto_import()
    def refresh(self):
        self.c.execute('INSERT OR IGNORE INTO profiles(name) SELECT DISTINCT character FROM turns');self.c.commit();names=[r[0] for r in self.c.execute('SELECT name FROM profiles ORDER BY name')];old=self.name or self.settings.value('character','');self.characters.blockSignals(True);self.characters.clear();self.characters.addItems(names);self.characters.setCurrentText(old if old in names else (names[0] if names else ''));self.characters.blockSignals(False);self.select(self.characters.currentText())
    def select(self,name):
        self.name=name;self.data=load(self.c,name);self.settings.setValue('character',name);self.pic.clear();r=self.c.execute('SELECT picture FROM profiles WHERE name=?',(name,)).fetchone()
        if r and r[0]:self.pic.setPixmap(QPixmap(r[0]).scaled(100,100,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        for w in (self.a,self.b):w.blockSignals(True);w.clear();w.addItems([str(t) for t in self.data]);w.blockSignals(False)
        self.b.blockSignals(True);self.b.setCurrentIndex(self.b.count()-1);self.b.blockSignals(False);self.render()
    def subset(self):
        i=self.period.currentIndex();ts=list(self.data)
        if 1<=i<=4:ts=ts[-[10,25,50,100][i-1]:]
        elif i==5 and ts:
            a,b=sorted((int(self.a.currentText()),int(self.b.currentText())));ts=[t for t in ts if a<=t<=b]
        elif i==6:ts=[t for t in ts if self.data[t]['date'] and self.da.date().toString('yyyy-MM-dd')<=self.data[t]['date'][:10]<=self.db.date().toString('yyyy-MM-dd')]
        return {t:self.data[t] for t in ts}
    def button(self,label,fn):
        b=QPushButton(label);b.clicked.connect(fn);self.layout.addWidget(b);return b
    def label(self,text,kind=''):
        l=QLabel(text);l.setWordWrap(True);l.setObjectName(kind);self.layout.addWidget(l);return l
    def table(self,headers,rows):
        w=QTableWidget(len(rows),len(headers));w.setHorizontalHeaderLabels(headers);w.setEditTriggers(QAbstractItemView.NoEditTriggers);w.setSortingEnabled(False)
        for i,row in enumerate(rows):
            for j,x in enumerate(row):
                item=QTableWidgetItem();item.setData(Qt.DisplayRole,x if isinstance(x,(int,float)) else fmt(x));w.setItem(i,j,item)
        w.setSortingEnabled(True);w.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);w.setMinimumHeight(min(500,max(130,35+len(rows)*30)));self.layout.addWidget(w);return w
    def plot(self,names,data=None):
        data=self.filtered if data is None else data;date=self.axis.currentIndex()==1;axis=pg.DateAxisItem(orientation='bottom') if date else pg.AxisItem('bottom');w=pg.PlotWidget(axisItems={'bottom':axis});w.setBackground('#101c29');w.setMinimumHeight(290);w.showGrid(x=True,y=True,alpha=.2);w.addLegend();w.setLabel('bottom','Betáplálás dátuma' if date else 'Forduló');colors=['#59c8bc','#c6a66b','#75a9e9','#b58ad8','#e58b91','#a5d178'];curves=[]
        for i,n in enumerate(names):
            pts=[(dt.datetime.fromisoformat(v['date']).timestamp() if date else t,val(v,n)) for t,v in data.items() if not date or v['date']];x=[p[0] for p in pts];y=[float('nan') if p[1] is None else p[1] for p in pts];curve=w.plot(x,y,pen=pg.mkPen(colors[i%6],width=2),name={'xp':'TP','kills':'Szörnyek'}.get(n,n),symbol='o',symbolSize=5,connect='finite');curves.append(curve)
        controls=QWidget();cl=QHBoxLayout(controls);cl.setContentsMargins(0,0,0,0)
        for n,curve in zip(names,curves):
            cb=QCheckBox(n);cb.setChecked(True);cb.toggled.connect(curve.setVisible);cl.addWidget(cb)
        self.layout.addWidget(controls);self.layout.addWidget(w);self.plots.append(w);tip=QLabel('');self.layout.addWidget(tip)
        def hover(pos):
            if w.sceneBoundingRect().contains(pos):
                x=w.getPlotItem().vb.mapSceneToView(pos).x();points=[(abs((dt.datetime.fromisoformat(v['date']).timestamp() if date else t)-x),t,v) for t,v in data.items() if not date or v['date']]
                if points:
                    _,t,v=min(points,key=lambda p:p[0]);tip.setText(f'{t}. forduló · {fmt(v["date"])} | '+' · '.join(f'{n}: {fmt(val(v,n))}' for n in names))
        w.scene().sigMouseMoved.connect(hover);self.button('Grafikon mentése PNG-be',lambda:self.png(w));self.button('Nagyítás visszaállítása',w.autoRange)
    def render(self,*_):
        if not hasattr(self,'scroll'):return
        i=self.nav.currentRow();i=max(i,0);self.a.setVisible(self.period.currentIndex()==5);self.b.setVisible(self.period.currentIndex()==5);self.da.setVisible(self.period.currentIndex()==6);self.db.setVisible(self.period.currentIndex()==6);self.filtered=d=self.subset();self.plots=[];page=QWidget();self.layout=QVBoxLayout(page);self.scroll.setWidget(page);self.label(PAGES[i],'heading');self.label(f'{self.name or "Nincs karakter"} · {len(d)} forduló a szűrésben')
        if i==8:self.profile()
        elif i==9:
            self.button('Fordulófájlok importálása',self.manual);self.button('Beállított mappák ellenőrzése',self.auto_import);self.table(['Forduló','Betáplálva','Forrás'],[(t,v['date'],v['source']) for t,v in d.items()])
        elif i==10:
            for f in ('CSV ZIP','XLSX','HTML'):self.button(f+' export',lambda checked=False,f=f:self.export(f))
        elif i==11:
            self.label('Adatbázis: '+str(DB));self.button('Régi SQLite-adatbázis átvétele',self.migrate);self.button('Adatbázis biztonsági mentése',self.backup);self.label('TF Nexus: az alkalmazás start.sh fájlját add meg indítási útvonalként.')
        elif not d:self.label('Nincs adat a kiválasztott időszakban. Importálj fordulókat a Fordulók oldalon.')
        else:
            a,b=min(d),max(d);skills=sorted(set().union(*(v['skills'] for v in d.values())));names=['Szint',*BASICS,*COMBAT_ORDER,*skills];headers=['Mutató','Első','Utolsó','Változás','Módosított változás']
            if i in (0,1):
                xp=[v['xp'] for v in d.values() if v['xp'] is not None];kills=[v['kills'] for v in d.values() if v['kills'] is not None];levels=[(t,val(v,'Szint')) for t,v in d.items() if val(v,'Szint') is not None];gain=levels[-1][1]-levels[0][1] if len(levels)>1 else None;pace=(levels[-1][0]-levels[0][0])/gain if gain and gain>0 else None
                self.label(f'Szint: {fmt(val(d[b],"Szint"))}   |   TP: {fmt(sum(xp) if xp else None)}   |   Szörnyek: {fmt(sum(kills) if kills else None)}','metric');self.label(f'Átlagos TP: {fmt(sum(xp)/len(xp) if xp else None)} ({len(xp)} ismert) · Átlagos szörnyölés: {fmt(sum(kills)/len(kills) if kills else None)} ({len(kills)} ismert) · Szintlépési sebesség: {fmt(pace)} forduló/szint');self.plot(['Szint']);self.plot(['xp']);self.plot(['kills'])
            elif i in (2,3):
                ns=BASICS if i==2 else COMBAT_ORDER;self.plot(ns);self.table(headers,compare(d,a,b,ns))
            elif i==4:
                search=QLineEdit();search.setPlaceholderText('Szakértelem keresése');self.layout.addWidget(search);ls=QListWidget();ls.setSelectionMode(QAbstractItemView.MultiSelection);ls.addItems(skills);ls.setMaximumHeight(180);self.layout.addWidget(ls);search.textChanged.connect(lambda q:[ls.item(j).setHidden(q.casefold() not in ls.item(j).text().casefold()) for j in range(ls.count())]);holder=QWidget();hl=QVBoxLayout(holder);self.layout.addWidget(holder)
                def redraw():
                    while hl.count():
                        it=hl.takeAt(0);it.widget().deleteLater()
                    old=self.layout;self.layout=hl;self.plot([x.text() for x in ls.selectedItems()][:5]);self.layout=old
                ls.itemSelectionChanged.connect(redraw);rank=sorted(compare(d,a,b,skills),key=lambda r:r[3] if r[3] is not None else -math.inf,reverse=True);self.table(headers,rank)
                if ls.count():ls.item(0).setSelected(True)
            elif i==5:self.table(['Rekord','Érték','Forduló','Dátum','Részlet'],records(d))
            elif i==6:
                aa=QComboBox();bb=QComboBox();aa.addItems(list(map(str,d)));bb.addItems(list(map(str,d)));bb.setCurrentIndex(bb.count()-1);self.layout.addWidget(aa);self.layout.addWidget(bb);holder=QWidget();hl=QVBoxLayout(holder);self.layout.addWidget(holder)
                def redraw():
                    while hl.count():hl.takeAt(0).widget().deleteLater()
                    old=self.layout;self.layout=hl;self.table(headers,compare(d,int(aa.currentText()),int(bb.currentText()),names));self.layout=old
                aa.currentIndexChanged.connect(redraw);bb.currentIndexChanged.connect(redraw);redraw()
            elif i==7:
                rows=[]
                for x,y in zip(d,list(d)[1:]):rows.extend((x,y,*r[:4]) for r in compare(d,x,y,names) if r[3] not in (None,0))
                self.table(['Előző ismert','Forduló','Mutató','Előtte','Utána','Változás'],rows)
            if i!=6:self.button('Aktuális időszak exportálása (XLSX)',lambda:self.export('XLSX'))
        self.layout.addStretch()
    def profile(self):
        self.button('Új karakter importálása',self.manual)
        if not self.name:return
        r=self.c.execute('SELECT ident,folder,picture,auto,notes FROM profiles WHERE name=?',(self.name,)).fetchone();self.label('Karakterazonosító: '+fmt(r[0]));folder=QLineEdit(r[1] or '');picture=QLineEdit(r[2] or '');notes=QTextEdit(r[4] or '');auto=QCheckBox('Automatikus import indításkor');auto.setChecked(bool(r[3]));self.label('Fordulómappa');self.layout.addWidget(folder);self.button('Mappa kiválasztása',lambda:folder.setText(QFileDialog.getExistingDirectory(self,'Fordulómappa') or folder.text()));self.label('Profilkép');self.layout.addWidget(picture);self.button('Kép kiválasztása',lambda:picture.setText(QFileDialog.getOpenFileName(self,'Profilkép','','Képek (*.png *.jpg *.jpeg *.webp)')[0] or picture.text()));self.layout.addWidget(auto);self.label('Megjegyzések');self.layout.addWidget(notes)
        def save():
            pic=picture.text();
            if pic and pathlib.Path(pic).is_file():
                target=HOME/('profile_'+hashlib.sha256(self.name.encode()).hexdigest()[:16]+pathlib.Path(pic).suffix)
                if pathlib.Path(pic).resolve()!=target.resolve():shutil.copy2(pic,target)
                pic=str(target)
            with self.c:self.c.execute('UPDATE profiles SET folder=?,picture=?,auto=?,notes=? WHERE name=?',(folder.text(),pic,int(auto.isChecked()),notes.toPlainText(),self.name))
            self.select(self.name)
        self.button('Profil mentése',save)
    def manual(self):
        paths=QFileDialog.getOpenFileNames(self,'Fordulók','','TF fordulók (*.html *.htm *.mhtml *.mht)')[0];self.start_import([pathlib.Path(p) for p in paths])
    def auto_import(self):
        paths=set()
        for folder, in self.c.execute('SELECT folder FROM profiles WHERE auto=1 AND folder<>\'\''):
            p=pathlib.Path(folder)
            if p.is_dir():paths.update(x for x in p.rglob('*') if x.is_file() and x.suffix.lower() in EXT)
        self.start_import(sorted(paths,key=lambda p:(p.suffix.lower() not in ('.mhtml','.mht'),str(p))))
    def start_import(self,paths):
        if not paths or self.worker and self.worker.isRunning():return
        self.worker=Worker(paths);self.progress.show();self.worker.progress.connect(self.update_progress);self.worker.done.connect(self.finished);self.worker.start()
    def update_progress(self,i,n,msg):self.progress.setMaximum(n);self.progress.setValue(i);self.status.setText(msg)
    def finished(self,errors):
        self.progress.hide();self.refresh();self.status.setText(f'Import befejezve · {len(errors)} hiba');
        if errors:QMessageBox.warning(self,'Importhibák','\n'.join(errors[:30]))
    def png(self,w):
        p=QFileDialog.getSaveFileName(self,'Grafikon','grafikon.png','PNG (*.png)')[0]
        if p:pg.exporters.ImageExporter(w.plotItem).export(p)
    def export(self,f):
        if not self.filtered:return
        ext={'CSV ZIP':'zip','XLSX':'xlsx','HTML':'html'}[f];p=QFileDialog.getSaveFileName(self,'Export',f'fejlodes.{ext}',f'*.{ext}')[0]
        if not p:return
        try:
            sets=datasets(self.filtered)
            if f=='XLSX':
                from openpyxl import Workbook
                from openpyxl.styles import Font,PatternFill
                w=Workbook();w.remove(w.active)
                for n,rows in sets.items():
                    s=w.create_sheet(n);[s.append(list(r)) for r in rows];s.freeze_panes='A2';s.auto_filter.ref=s.dimensions
                    for cell in s[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='205052')
                    for col in s.columns:s.column_dimensions[col[0].column_letter].width=min(65,max(14,max(len(str(c.value or '')) for c in col)+2))
                w.save(p)
            elif f=='CSV ZIP':
                with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
                    for n,rows in sets.items():
                        s=io.StringIO();csv.writer(s,delimiter=';').writerows(rows);z.writestr(n+'.csv',s.getvalue().encode('utf-8-sig'))
            else:
                tmp=sqlite3.connect(':memory:');self.c.backup(tmp);ts=list(self.filtered);marks=','.join('?' for _ in ts)
                for table in ('turn_metrics','stats','skills','items','turns'):tmp.execute(f'DELETE FROM {table} WHERE character=? AND turn NOT IN ({marks})',(self.name,*ts))
                pathlib.Path(p).write_text(report(tmp,self.name).replace('0.6.1','1.0'),encoding='utf-8');tmp.close()
            self.status.setText('Export elkészült: '+p)
        except Exception as e:QMessageBox.warning(self,'Exporthiba',str(e))
    def backup(self):
        p=QFileDialog.getSaveFileName(self,'Mentés','tf_backup.sqlite3','SQLite (*.sqlite3)')[0]
        if p and pathlib.Path(p).resolve()!=DB.resolve():
            with sqlite3.connect(p) as target:self.c.backup(target)
    def migrate(self):
        if self.worker and self.worker.isRunning():return
        p=QFileDialog.getOpenFileName(self,'Régi adatbázis','','SQLite (*.sqlite3 *.db)')[0]
        if not p or pathlib.Path(p).resolve()==DB.resolve():return
        if QMessageBox.question(self,'Átvétel','A jelenlegi adatbázist biztonsági mentés után lecseréljük a kiválasztott adatbázis másolatára. Folytatod?')!=QMessageBox.Yes:return
        try:
            old=sqlite3.connect('file:'+pathlib.Path(p).resolve().as_posix()+'?mode=ro',uri=True);old.execute('SELECT character,turn FROM turns LIMIT 1');backup=sqlite3.connect(HOME/('backup_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S')+'.sqlite3'));self.c.backup(backup);backup.close();old.backup(self.c);old.close();self.c.close();self.c=connect(DB);self.refresh()
        except Exception as e:QMessageBox.warning(self,'Átvételi hiba',str(e))
    def closeEvent(self,e):
        if self.worker and self.worker.isRunning():QMessageBox.information(self,'Import','Várd meg az import befejezését.');e.ignore();return
        self.settings.setValue('geometry',self.saveGeometry());self.settings.setValue('axis',self.axis.currentIndex());self.settings.setValue('period',self.period.currentIndex());self.c.close();e.accept()
if __name__=='__main__':
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setStyleSheet(STYLE);w=Window();w.show();sys.exit(app.exec())
