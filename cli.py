"""Command-line interface for Unity PS3 submission assets."""
import argparse, json, os, shutil, subprocess, tempfile, datetime, locale
from pathlib import Path
from PIL import Image, ImageOps
SETTINGS=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'PS3ExportToolkit'/'settings.json'
LANGS='en es fr de it pt ru ja zh ko pl uk'.split()
WORDS=[['Select project','Import project','Create project','Convert background','Convert icon','Convert audio','Check tools','Change language','Exit','Project folder','File path','Done'],['Seleccionar proyecto','Importar proyecto','Crear proyecto','Convertir fondo','Convertir icono','Convertir audio','Comprobar herramientas','Cambiar idioma','Salir','Carpeta del proyecto','Ruta del archivo','Listo'],['Choisir un projet','Importer un projet','Créer un projet','Convertir le fond','Convertir l’icône','Convertir audio','Vérifier les outils','Changer la langue','Quitter','Dossier du projet','Chemin du fichier','Terminé'],['Projekt wählen','Projekt importieren','Projekt erstellen','Hintergrund konvertieren','Symbol konvertieren','Audio konvertieren','Werkzeuge prüfen','Sprache ändern','Beenden','Projektordner','Dateipfad','Fertig'],['Seleziona progetto','Importa progetto','Crea progetto','Converti sfondo','Converti icona','Converti audio','Verifica strumenti','Cambia lingua','Esci','Cartella progetto','Percorso file','Fatto'],['Selecionar projeto','Importar projeto','Criar projeto','Converter fundo','Converter ícone','Converter áudio','Verificar ferramentas','Alterar idioma','Sair','Pasta do projeto','Caminho do arquivo','Concluído'],['Выбрать проект','Импорт проекта','Создать проект','Преобразовать фон','Преобразовать значок','Преобразовать аудио','Проверить инструменты','Сменить язык','Выход','Папка проекта','Путь файла','Готово'],['プロジェクト選択','インポート','新規プロジェクト','背景変換','アイコン変換','音声変換','ツール確認','言語変更','終了','プロジェクトフォルダ','ファイルパス','完了'],['选择项目','导入项目','新建项目','转换背景','转换图标','转换音频','检查工具','更改语言','退出','项目文件夹','文件路径','完成'],['프로젝트 선택','프로젝트 가져오기','프로젝트 만들기','배경 변환','아이콘 변환','오디오 변환','도구 확인','언어 변경','종료','프로젝트 폴더','파일 경로','완료'],['Wybierz projekt','Importuj projekt','Utwórz projekt','Konwertuj tło','Konwertuj ikonę','Konwertuj audio','Sprawdź narzędzia','Zmień język','Wyjdź','Folder projektu','Ścieżka pliku','Gotowe'],['Вибрати проєкт','Імпорт проєкту','Створити проєкт','Конвертувати фон','Конвертувати іконку','Конвертувати аудіо','Перевірити інструменти','Змінити мову','Вихід','Папка проєкту','Шлях файлу','Готово']]
def load():
 try:return json.loads(SETTINGS.read_text(encoding='utf8'))
 except (OSError,ValueError):return {}
def save(s):
 SETTINGS.parent.mkdir(parents=True,exist_ok=True); SETTINGS.write_text(json.dumps(s,indent=2),encoding='utf8')
def project(p,s):
 p=Path(p).resolve()
 if not all((p/x).is_dir() for x in ('Assets','ProjectSettings')):raise ValueError('Invalid Unity project')
 s['recent']=[str(p)]+[x for x in s.get('recent',[]) if x!=str(p)]; save(s); return p
def progress(n,msg):print(f'[{"#"*(n//5):<20}] {n:3}% {msg}',flush=True)
def convert(p,src,name,size,mode,ffmpeg,encoder):
 d=p/'Assets'/'PS3 Submission Package'; d.mkdir(exist_ok=True); dest=d/name
 with tempfile.TemporaryDirectory() as tmp:
  out=Path(tmp)/name; progress(0,'Reading '+str(src))
  if size:
   with Image.open(src) as im:
    im=ImageOps.exif_transpose(im).convert('RGBA'); progress(30,'Resizing')
    im=im.resize(size,Image.Resampling.LANCZOS) if mode=='stretch' else ImageOps.pad(im,size,Image.Resampling.LANCZOS,color='black') if mode=='pad' else ImageOps.fit(im,size,Image.Resampling.LANCZOS); im.save(out)
  elif Path(src).suffix.lower()=='.at3':shutil.copyfile(src,out)
  else:
   if not encoder:raise ValueError('Specify --encoder with a compatible at3tool executable')
   wav=Path(tmp)/'input.wav'; progress(20,'Decoding audio'); subprocess.run([ffmpeg,'-y','-i',src,'-ac','2','-ar','48000',str(wav)],check=True); progress(60,'Encoding audio'); subprocess.run([encoder,'-e','-br','96',str(wav),str(out)],check=True)
  if not size and out.read_bytes()[:4]!=b'RIFF':raise ValueError('Expected RIFF audio')
  progress(85,'Saving');
  if dest.exists():
   backup=p/'PS3ToolkitBackups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'); backup.mkdir(parents=True); shutil.copy2(dest,backup/name)
  shutil.copy2(out,dest); progress(100,str(dest))
def main():
 a=argparse.ArgumentParser(description='PS3 Export Toolkit v4'); a.add_argument('--lang',choices=LANGS); a.add_argument('--project'); a.add_argument('--import',dest='import_path'); a.add_argument('--list-projects',action='store_true'); a.add_argument('--new-project'); a.add_argument('--unity'); a.add_argument('--background'); a.add_argument('--icon'); a.add_argument('--audio'); a.add_argument('--mode',choices=['crop','stretch','pad'],default='crop'); a.add_argument('--background-size',nargs=2,type=int,default=[1920,1080]); a.add_argument('--icon-size',nargs=2,type=int,default=[320,176]); a.add_argument('--ffmpeg',default='ffmpeg'); a.add_argument('--encoder'); a.add_argument('--check',action='store_true'); a.add_argument('--gui',action='store_true'); a.add_argument('--scan-unity',nargs='*'); args=a.parse_args(); s=load()
 lang=args.lang or s.get('lang') or (locale.getlocale()[0] or 'en').split('_')[0]; lang=lang if lang in LANGS else 'en'; s['lang']=lang; save(s)
 if args.gui:
  from gui import main as gui_main
  gui_main(); return
 if args.scan_unity is not None:
  import discovery
  found=discovery.scan(args.scan_unity) if args.scan_unity else discovery.quick(); s['editors']=list(dict.fromkeys(found+s.get('editors',[]))); save(s); print('\n'.join(found)); return
 if args.import_path:project(args.import_path,s)
 if args.new_project:
  if not args.unity: a.error('--new-project requires --unity')
  if Path(args.new_project).exists():a.error('Project path already exists')
  subprocess.Popen([args.unity,'-createProject',args.new_project]); return
 if args.list_projects:print('\n'.join(s.get('recent',[])))
 if args.check:print('Pillow: OK'); print('FFmpeg:',shutil.which(args.ffmpeg) or 'MISSING'); print('ATRAC encoder:',args.encoder or 'Not configured')
 if any([args.background,args.icon,args.audio]):
  p=project(args.project or (s.get('recent') or [''])[0],s)
  for src,name,size in [(args.background,'BACKGROUND0.PNG',args.background_size),(args.icon,'ICON0.PNG',args.icon_size),(args.audio,'SND0.AT3',None)]:
   if src:convert(p,src,name,size,args.mode,args.ffmpeg,args.encoder)
 elif not any([args.import_path,args.list_projects,args.check]):
  while True:
   w=WORDS[LANGS.index(lang)]; print('\nPS3 EXPORT TOOLKIT V4.0'); print('\n'.join(f'{i+1 if i<8 else 0}. {x}' for i,x in enumerate(w[:9]))); c=input('> ').strip()
   try:
    if c=='0':return
    if c=='8':print(' '.join(LANGS)); lang=input('> ').strip(); lang=lang if lang in LANGS else 'en'; s['lang']=lang; save(s)
    elif c=='1':
     for i,p in enumerate(s.get('recent',[]),1):print(i,p)
     project(s['recent'][int(input('> '))-1],s)
    elif c=='2':project(input(w[9]+': ').strip('"'),s)
    elif c=='3':subprocess.Popen([input('Unity.exe: ').strip('"'),'-createProject',input(w[9]+': ').strip('"')])
    elif c in ('4','5','6'):
     p=project((s.get('recent') or [None])[0] or input(w[9]+': '),s); src=input(w[10]+': ').strip('"'); name,size={'4':('BACKGROUND0.PNG',(1920,1080)),'5':('ICON0.PNG',(320,176)),'6':('SND0.AT3',None)}[c]; convert(p,src,name,size,args.mode,args.ffmpeg,args.encoder or (input('ATRAC encoder: ').strip('"') if c=='6' and not src.lower().endswith('.at3') else None))
    elif c=='7':print('Pillow: OK; FFmpeg:',shutil.which(args.ffmpeg) or 'MISSING')
   except (ValueError,OSError,IndexError,KeyError,subprocess.CalledProcessError) as e:print('ERROR:',e)
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,subprocess.CalledProcessError) as e:raise SystemExit(str(e))
