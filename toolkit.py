import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import json, os, re, shutil, subprocess, tempfile, datetime, xml.etree.ElementTree as ET
from PIL import Image, ImageOps

class App:
 def __init__(self, root):
  self.root=root; root.title('PS3 Toolkit | Unity 5.4'); root.geometry('950x790'); self.v={}
  frame=ttk.Frame(root,padding=16); frame.pack(fill='both',expand=True); frame.columnconfigure(1,weight=1)
  fields=[('project','Proyecto Unity',''),('target','Carpeta PS3 (dentro de Assets)',''),('title','Nombre del juego','Mi juego'),('tid','Title ID','GAME00001'),('suffix','Identificador de contenido (16 caracteres)','MYGAME0000000000'),('prefix','Prefijo Content ID','UP0001'),('version','Versión','01.00'),('appver','Versión aplicación','01.00'),('parental','Nivel parental','3'),('background','BACKGROUND0 (1920 × 1080)',''),('icon','ICON0 (320 × 176)',''),('audio','Audio MP3 / OGG / WAV / AT3',''),('ffmpeg','FFmpeg (exe o PATH)','ffmpeg'),('encoder','Codificador ATRAC3+ (at3tool.exe)','')]
  for i,(k,label,default) in enumerate(fields):
   self.v[k]=tk.StringVar(value=default); ttk.Label(frame,text=label).grid(row=i,column=0,sticky='w',pady=3); ttk.Entry(frame,textvariable=self.v[k]).grid(row=i,column=1,sticky='ew',padx=8)
   if k in ('project','target','background','icon','audio','ffmpeg','encoder'): ttk.Button(frame,text='Buscar',command=lambda k=k:self.browse(k)).grid(row=i,column=2)
  self.mode=tk.StringVar(value='Recortar'); ttk.Label(frame,text='Ajuste de imágenes').grid(row=14,column=0,sticky='w'); ttk.Combobox(frame,textvariable=self.mode,values=['Recortar','Estirar','Bordes negros'],state='readonly').grid(row=14,column=1,sticky='ew',padx=8)
  ttk.Button(frame,text='Buscar proyectos Unity',command=self.projects).grid(row=15,column=0,pady=8); ttk.Button(frame,text='Cargar configuración existente',command=self.load).grid(row=15,column=1,sticky='w'); ttk.Button(frame,text='Generar archivos',command=self.generate).grid(row=16,column=1,sticky='ew',pady=8)
  self.log=tk.Text(frame,height=7,wrap='word'); self.log.grid(row=17,column=0,columnspan=3,sticky='nsew'); frame.rowconfigure(17,weight=1)
  self.settings=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'PS3ExportToolkit'/'settings.json'
  try:self.state=json.loads(self.settings.read_text(encoding='utf-8'))
  except (OSError,ValueError):self.state={}
  bar=ttk.Frame(frame); bar.grid(row=18,column=0,columnspan=3,sticky='ew',pady=8)
  for label,cmd in [('Importar proyecto',lambda:self.browse('project')),('Nuevo proyecto',self.new_project),('Proyectos recientes / Unity',self.registered),('Carpeta de proyectos',self.projects)]:ttk.Button(bar,text=label,command=cmd).pack(side='left',padx=3)
  self.root.after(200,self.startup)
 def save_state(self):
  self.settings.parent.mkdir(parents=True,exist_ok=True); self.settings.write_text(json.dumps(self.state,indent=2),encoding='utf-8')
 def startup(self):
  if not self.state.get('asked'):
   self.state['asked']=True; self.save_state()
   if messagebox.askyesno('Unity','¿Quieres indicar dónde guardas tus proyectos de Unity?'):self.projects()
   else:self.registered()
  else:self.registered()
 def select_project(self,p):
  p=Path(p).resolve()
  if not (p/'Assets').is_dir() or not (p/'ProjectSettings').is_dir():return messagebox.showerror('Unity','No es un proyecto Unity válido')
  self.v['project'].set(str(p)); self.state['recent']=[str(p)]+[x for x in self.state.get('recent',[]) if x!=str(p)][:29]; self.save_state(); self.detect()
 def registered(self):
  found=list(self.state.get('recent',[])); hub=Path(os.environ.get('APPDATA',str(Path.home())))/'UnityHub'
  def walk(obj):
   if isinstance(obj,dict):
    for k,v in obj.items():walk(k); walk(v)
   elif isinstance(obj,list):
    for v in obj:walk(v)
   elif isinstance(obj,str):
    try:
     p=Path(obj)
     if p.is_absolute() and (p/'Assets').is_dir() and (p/'ProjectSettings').is_dir():found.append(str(p))
    except (OSError,ValueError):pass
  for name in ('projects-v1.json','projects.json','projects-v2.json'):
   try:walk(json.loads((hub/name).read_text(encoding='utf-8-sig')))
   except (OSError,ValueError):pass
  try:
   import winreg
   with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Unity Technologies\Unity Editor 5.x') as key:
    for i in range(winreg.QueryInfoKey(key)[1]):
     n,v,_=winreg.EnumValue(key,i)
     if 'recent' in n.lower() and 'project' in n.lower():walk(v.decode('utf-8',errors='ignore').strip('\x00') if isinstance(v,bytes) else v)
  except (ImportError,OSError):pass
  found=list(dict.fromkeys(x for x in found if (Path(x)/'Assets').is_dir() and (Path(x)/'ProjectSettings').is_dir()))
  if found:self.choose(found)
  else:self.say('No se encontraron proyectos registrados. Usa Importar proyecto o Carpeta de proyectos.')
 def new_project(self):
  from tkinter import simpledialog
  exe=filedialog.askopenfilename(title='Selecciona Unity.exe (por ejemplo Unity 5.4.0b3)',filetypes=[('Unity','Unity.exe'),('Todos','*.*')])
  if not exe:return
  base=filedialog.askdirectory(title='Dónde crear el proyecto')
  if not base:return
  name=simpledialog.askstring('Nuevo proyecto','Nombre de la carpeta:')
  if not name:return
  if name in ('.','..') or re.search(r'[<>:"/\\|?*]',name):return messagebox.showerror('Unity','Nombre inválido')
  p=Path(base)/name
  if p.exists():return messagebox.showerror('Unity','La carpeta ya existe')
  try:proc=subprocess.Popen([exe,'-createProject',str(p)])
  except OSError as e:return messagebox.showerror('Unity',str(e))
  self.say('Creando proyecto con Unity: '+str(p))
  def poll():
   if (p/'Assets').is_dir() and (p/'ProjectSettings').is_dir():self.select_project(p)
   elif proc.poll() is not None:self.say('Unity terminó sin crear un proyecto válido.')
   else:self.root.after(1500,poll)
  self.root.after(1500,poll)

 def val(self,k): return self.v[k].get().strip()
 def say(self,s): self.log.insert('end',str(s)+'\n'); self.log.see('end'); self.root.update_idletasks()
 def browse(self,k):
  p=filedialog.askdirectory() if k in ('project','target') else filedialog.askopenfilename()
  if p:
   self.v[k].set(p)
   if k=='project': self.select_project(p)
   if k=='target': self.load()
 def projects(self):
  base=filedialog.askdirectory(title='Carpeta donde guardas tus proyectos Unity')
  if not base:return
  self.state['base']=base; self.save_state()
  found=[]
  for d,dirs,files in os.walk(base):
   dirs[:]=[x for x in dirs if x not in ('Library','Temp','Packages','.git','obj')]
   if 'Assets' in dirs and 'ProjectSettings' in dirs: found.append(d); dirs[:]=[]
  if not found: return messagebox.showinfo('Unity','No se encontraron proyectos')
  self.choose(found)
 def choose(self,found):
  win=tk.Toplevel(self.root); win.title('Selecciona proyecto'); box=tk.Listbox(win,width=100,height=15); box.pack(fill='both',expand=True)
  for p in found:box.insert('end',p)
  def pick():
   if box.curselection(): p=found[box.curselection()[0]]; win.destroy(); self.select_project(p)
  ttk.Button(win,text='Seleccionar',command=pick).pack(); box.bind('<Double-1>',lambda e:pick())
 def detect(self):
  assets=Path(self.val('project'))/'Assets'; self.v['target'].set('')
  if not assets.is_dir():return messagebox.showerror('Unity','No existe Assets')
  exact=assets/'PS3 Submission Package'
  for k,v in [('title','Mi juego'),('tid','GAME00001'),('suffix','MYGAME0000000000'),('prefix','UP0001'),('version','01.00'),('appver','01.00'),('parental','3'),('background',''),('icon',''),('audio','')]:self.v[k].set(v)
  if exact.is_dir():self.v['target'].set(str(exact)); self.load(); return
  matches=[p for p in assets.rglob('*') if p.is_file() and p.name.lower() in ('titleconfig.xml','dlcconfig.txt')]; dirs=sorted(set(p.parent for p in matches))
  if len(dirs)==1:self.v['target'].set(str(dirs[0])); self.load()
  elif not dirs:
   if messagebox.askyesno('PS3','¿Crear Assets/PS3 Submission Package?'):
    exact.mkdir(); self.v['target'].set(str(exact))
  else:
   self.say('Selecciona la carpeta PS3 manualmente. Candidatas: '+', '.join(map(str,dirs)))
 def existing(self,folder,name): return next((p for p in folder.iterdir() if p.name.lower()==name.lower()),folder/name)
 def load(self):
  if not self.val('target'):return
  d=Path(self.val('target'))
  try:
   p=self.existing(d,'TITLECONFIG.XML')
   if p.exists():
    m={x.get('key'):x.text for x in ET.parse(p).getroot().findall('param')}
    for k,key in [('title','TITLE'),('tid','TITLE_ID'),('version','VERSION'),('appver','APP_VER'),('parental','PARENTAL_LEVEL')]:
     if m.get(key):self.v[k].set(m[key])
   p=self.existing(d,'DLCconfig.txt')
   if p.exists():
    m=re.search(r'ContentID\s*=\s*([A-Z]{2}\d{4})-[A-Z0-9]{9}_00-([A-Z0-9]{16})',p.read_text(encoding='utf-8-sig'))
    if m:self.v['prefix'].set(m[1]); self.v['suffix'].set(m[2])
   self.say('Configuración cargada: '+str(d))
  except Exception as e:messagebox.showerror('Error',str(e))
 def generate(self):
  try:self.run(); messagebox.showinfo('PS3 Toolkit','Archivos generados correctamente')
  except Exception as e:self.say(e); messagebox.showerror('Error',str(e))
 def run(self):
  if not self.val('project') or not self.val('target'):raise ValueError('Selecciona proyecto y carpeta PS3')
  d=Path(self.val('target')).resolve(); assets=(Path(self.val('project'))/'Assets').resolve()
  if not d.is_dir() or not d.is_relative_to(assets):raise ValueError('La carpeta debe estar dentro de Assets')
  tid=self.val('tid').upper(); suffix=self.val('suffix').upper(); prefix=self.val('prefix').upper()
  for value,pattern in [(tid,r'[A-Z0-9]{9}'),(suffix,r'[A-Z0-9]{16}'),(prefix,r'[A-Z]{2}\d{4}'),(self.val('version'),r'\d{2}\.\d{2}'),(self.val('appver'),r'\d{2}\.\d{2}'),(self.val('parental'),r'(?:[0-9]|10|11)')]:
   if not re.fullmatch(pattern,value):raise ValueError('Valor incorrecto: '+value)
  if not self.val('title'):raise ValueError('Nombre vacío')
  with tempfile.TemporaryDirectory() as tmp:
   t=Path(tmp); xp=self.existing(d,'TITLECONFIG.XML'); tree=ET.parse(xp if xp.exists() else Path(__file__).parent/'templates'/'TITLECONFIG.XML'); r=tree.getroot()
   for key,value in [('TITLE',self.val('title')),('TITLE_ID',tid),('VERSION',self.val('version')),('APP_VER',self.val('appver')),('PARENTAL_LEVEL',self.val('parental'))]:
    node=next((x for x in r.findall('param') if x.get('key')==key),None)
    if node is None:node=ET.SubElement(r,'param',key=key)
    node.text=value
   ET.indent(tree,space='  '); (t/'TITLECONFIG.XML').write_bytes(b'<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n'+ET.tostring(r,encoding='utf-8')+b'\n')
   dp=self.existing(d,'DLCconfig.txt'); content=(dp if dp.exists() else Path(__file__).parent/'templates'/'DLCconfig.txt').read_text(encoding='utf-8-sig'); cid=f'{prefix}-{tid}_00-{suffix}'; content,n=re.subn(r'(?im)^\s*ContentID\s*=.*$',f'ContentID = {cid}',content); content=content if n else f'ContentID = {cid}\n'+content; (t/'DLCconfig.txt').write_text(content,encoding='utf-8')
   for k,name,size in [('background','BACKGROUND0.PNG',(1920,1080)),('icon','ICON0.PNG',(320,176))]:
    if self.val(k):
     with Image.open(self.val(k)) as im:
      im=ImageOps.exif_transpose(im).convert('RGBA'); mode=self.mode.get(); im=im.resize(size,Image.Resampling.LANCZOS) if mode=='Estirar' else ImageOps.fit(im,size,Image.Resampling.LANCZOS) if mode=='Recortar' else ImageOps.pad(im,size,Image.Resampling.LANCZOS,color='black'); im.save(t/name)
   if self.val('audio'):
    a=Path(self.val('audio')); out=t/'SND0.AT3'
    if a.suffix.lower()=='.at3':shutil.copyfile(a,out)
    else:
     if not self.val('encoder'):raise ValueError('Selecciona at3tool.exe para convertir audio. FFmpeg no codifica ATRAC3+.')
     wav=t/'input.wav'; self.say('Convirtiendo audio…'); subprocess.run([self.val('ffmpeg'),'-y','-i',str(a),'-ac','2','-ar','48000','-c:a','pcm_s16le',str(wav)],check=True,capture_output=True); subprocess.run([self.val('encoder'),'-e','-br','96',str(wav),str(out)],check=True,capture_output=True); wav.unlink()
    if not out.exists() or out.read_bytes()[:4]!=b'RIFF':raise ValueError('AT3 inválido: se esperaba contenedor RIFF')
    if out.stat().st_size>500000: self.say('Aviso: audio superior a 500 KB; comprueba los límites de tu exportador.')
   backup=assets.parent/'PS3ToolkitBackups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'); backup.mkdir(parents=True)
   for p in t.iterdir():
    dest=self.existing(d,p.name)
    if dest.exists():shutil.copy2(dest,backup/dest.name)
    shutil.copy2(p,dest); self.say('Guardado: '+str(dest))
   self.say('Copia de seguridad: '+str(backup))
if __name__=='__main__':
 root=tk.Tk(); App(root); root.mainloop()
