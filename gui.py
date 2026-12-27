"""Desktop interface; CLI remains available separately."""
import sys, subprocess, locale, json
from pathlib import Path
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QFileDialog,QInputDialog,QPlainTextEdit,QProgressBar,QMessageBox,QSpinBox,QGroupBox)
from PySide6.QtGui import QPixmap
import cli, discovery

class Worker(QThread):
    line=Signal(str); result=Signal(object); error=Signal(str)
    def __init__(self,fn): super().__init__(); self.fn=fn
    def run(self):
        try:self.result.emit(self.fn(self.line.emit))
        except Exception as e:self.error.emit(str(e))

class Window(QWidget):
    def __init__(self):
        super().__init__(); self.s=cli.load(); self.setWindowTitle('PS3 Export Toolkit 4.0'); self.resize(880,760); self.worker=None
        self.lang=self.s.get('lang', (locale.getlocale()[0] or 'en').split('_')[0]); self.lang=self.lang if self.lang in cli.LANGS else 'en'
        self.layout=QVBoxLayout(self); self.layout.setContentsMargins(26,24,26,24); self.layout.setSpacing(12)
        top=QHBoxLayout(); title=QLabel('PS3 Export Toolkit'); title.setStyleSheet('font-size:30px;font-weight:700'); top.addWidget(title); top.addStretch(); self.languages=QComboBox(); self.languages.addItems(cli.LANGS); self.languages.setCurrentText(self.lang); top.addWidget(self.languages); self.layout.addLayout(top)
        self.buttons=[]; self.editors=QComboBox(); self.projects=QComboBox(); self.group('UNITY INSTALLATIONS',self.editors,[('Scan drives',self.scan_drives),('Locate Unity.exe',self.locate),('Refresh',self.refresh)])
        self.group('PROJECTS',self.projects,[(0,self.select), (1,self.import_project),(2,self.create),( 'Scan folder',self.scan_projects),('Open in Unity',self.open_project)])
        self.group('PS3 SUBMISSION PACKAGE',None,[(3,lambda:self.media('background')),(4,lambda:self.media('icon')),(5,lambda:self.media('audio')),('Package settings',self.config),(6,self.check)])
        row=QHBoxLayout(); self.mode=QComboBox(); self.mode.addItems(['crop','pad','stretch']); row.addWidget(QLabel('Image fit')); row.addWidget(self.mode); self.width=QSpinBox(); self.height=QSpinBox();
        for spin in (self.width,self.height):spin.setRange(0,8192); spin.setSpecialValueText('Auto'); row.addWidget(spin)
        self.layout.addLayout(row); self.preview=QLabel(); self.preview.setAlignment(Qt.AlignCenter); self.layout.addWidget(self.preview)
        self.bar=QProgressBar(); self.layout.addWidget(self.bar); self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.layout.addWidget(self.log,1)
        self.languages.currentTextChanged.connect(self.translate); self.translate(self.lang); self.fill()
        if not self.s.get('asked_v4'):
            self.s['asked_v4']=True; cli.save(self.s); self.scan_projects()
        else:self.refresh()
    def group(self,name,combo,actions):
        g=QGroupBox(name); l=QVBoxLayout(g); self.layout.addWidget(g)
        if combo:l.addWidget(combo)
        r=QHBoxLayout(); l.addLayout(r)
        for label,fn in actions:
            b=QPushButton(str(label)); b.clicked.connect(fn); r.addWidget(b); self.buttons.append((b,label))
    def translate(self,lang):
        self.lang=lang; self.s['lang']=lang; cli.save(self.s)
        for b,label in self.buttons:b.setText(cli.WORDS[cli.LANGS.index(lang)][label] if isinstance(label,int) else label)
    def fill(self):
        self.editors.clear()
        for p in self.s.get('editors',[]):
            if Path(p).is_file():self.editors.addItem(f'{discovery.version(p)} | {"PS3Support" if discovery.ps3(p) else "PS3 not detected"} | {p}',p)
        self.projects.clear()
        for p in self.s.get('recent',[]):
            if Path(p,'Assets').is_dir():self.projects.addItem(p,p)
    def add(self,key,items):
        self.s=cli.load(); self.s[key]=list(dict.fromkeys(items+self.s.get(key,[]))); cli.save(self.s); self.fill()
    def job(self,fn,done=lambda x:None):
        if self.worker and self.worker.isRunning():return
        self.bar.setRange(0,0); self.worker=Worker(fn); self.worker.line.connect(self.output); self.worker.result.connect(done); self.worker.error.connect(lambda x:self.output('ERROR: '+x)); self.worker.finished.connect(lambda:self.bar.setRange(0,100)); self.worker.start()
    def output(self,x):
        self.log.appendPlainText(x)
        import re
        m=re.search(r'\]\s*(\d+)%',x)
        if m:self.bar.setRange(0,100); self.bar.setValue(int(m[1]))
    def refresh(self):self.job(lambda emit:discovery.quick(),lambda x:self.add('editors',x))
    def scan_drives(self):
        roots=discovery.drives(); chosen,ok=QInputDialog.getItem(self,'Scan drives','Drive (full scan may take time)',['All drives']+list(map(str,roots)),0,False)
        if ok:self.job(lambda emit:discovery.scan(roots if chosen=='All drives' else [chosen],notify=emit),lambda x:self.add('editors',x))
    def locate(self):
        p,_=QFileDialog.getOpenFileName(self,'Locate Unity.exe','','Unity (Unity.exe)')
        if p:self.add('editors',[p])
    def scan_projects(self):
        p=QFileDialog.getExistingDirectory(self,'Where are your Unity projects?')
        if p:self.job(lambda emit:discovery.scan([p],'project',emit),lambda x:self.add('recent',x))
    def import_project(self):
        p=QFileDialog.getExistingDirectory(self,'Import Unity project')
        if p:
            try:cli.project(p,self.s); self.fill()
            except ValueError as e:self.output(str(e))
    def select(self):self.output(str(self.projects.currentData() or 'No project selected'))
    def open_project(self):
        if self.editors.currentData() and self.projects.currentData():subprocess.Popen([self.editors.currentData(),'-projectPath',self.projects.currentData()])
    def create(self):
        exe=self.editors.currentData(); base=QFileDialog.getExistingDirectory(self,'Project parent folder') if exe else ''
        if not base:return
        name,ok=QInputDialog.getText(self,'New project','Folder name'); p=Path(base)/name
        if ok and name and Path(name).name==name and not p.exists():
            subprocess.Popen([exe,'-createProject',str(p)]); self.output('Unity launched. Import the project after creation: '+str(p))
    def command(self,args):
        def run(emit):
            with subprocess.Popen([sys.executable,'-u',str(Path(__file__).with_name('cli.py')),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',creationflags=0x08000000 if sys.platform=='win32' else 0) as p:
                for line in p.stdout:emit(line.rstrip())
                if p.wait():raise RuntimeError('Command failed')
        self.job(run)
    def media(self,kind):
        p=self.projects.currentData()
        if not p:return self.output('Select a project first')
        src,_=QFileDialog.getOpenFileName(self,'Select source')
        if not src:return
        args=['--project',p,'--'+kind,src,'--mode',self.mode.currentText()]
        if kind!='audio':
            pix=QPixmap(src); self.preview.setPixmap(pix.scaled(260,120,Qt.KeepAspectRatio,Qt.SmoothTransformation));
            if self.width.value() and self.height.value():args+=['--'+kind+'-size',str(self.width.value()),str(self.height.value())]
        elif not src.lower().endswith('.at3'):
            encoder,_=QFileDialog.getOpenFileName(self,'Select compatible ATRAC encoder')
            if not encoder:return
            args+=['--encoder',encoder]
        self.command(args)
    def check(self):self.command(['--check'])
    def config(self):
        p=self.projects.currentData()
        if not p:return self.output('Select a project first')
        subprocess.Popen([sys.executable,str(Path(__file__).with_name('toolkit.py'))])
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():self.output('Wait for the current operation to finish.'); event.ignore()
        else:event.accept()

def main():
    app=QApplication(sys.argv); app.setStyle('Fusion'); app.setStyleSheet('QWidget{background:#171c26;color:#e8edf5;font-size:13px} QGroupBox{border:1px solid #394356;border-radius:9px;margin-top:12px;padding:12px;font-weight:600} QGroupBox::title{subcontrol-origin:margin;left:12px} QPushButton,QComboBox,QSpinBox{background:#293449;border:1px solid #45536b;border-radius:6px;padding:8px} QPushButton:hover{background:#38557a} QPlainTextEdit{background:#10141c;border-radius:6px} QProgressBar{border:1px solid #45536b;text-align:center;border-radius:5px} QProgressBar::chunk{background:#4389df}'); w=Window(); w.show(); return app.exec()
if __name__=='__main__':sys.exit(main())
