"""Unity installation and project discovery."""
import os, re, subprocess, shutil
from pathlib import Path

def drives():
    if os.name == 'nt':
        import ctypes
        mask=ctypes.windll.kernel32.GetLogicalDrives()
        return [Path(f'{chr(65+i)}:/') for i in range(26) if mask & (1<<i)]
    return [Path.home()]

def version(exe):
    for p in Path(exe).parents:
        if re.fullmatch(r'\d+\.\d+\.\d+[abfp]\d+',p.name): return p.name
    if os.name=='nt':
        try:
            env=dict(os.environ, UNITY_TOOLKIT_EXE=str(exe))
            return subprocess.check_output(['powershell','-NoProfile','-Command','(Get-Item -LiteralPath $env:UNITY_TOOLKIT_EXE).VersionInfo.ProductVersion'],env=env,creationflags=0x08000000,timeout=8,text=True).strip() or 'Unknown'
        except (OSError,subprocess.SubprocessError): pass
    return 'Unknown'

def scan(roots, kind='unity', notify=lambda x:None):
    found=[]
    for root in roots:
        for folder, dirs, files in os.walk(root,followlinks=False):
            dirs[:]=[d for d in dirs if d.lower() not in {'library','temp','.git','node_modules','$recycle.bin','system volume information','windows','obj'} and not Path(folder,d).is_symlink()]
            if kind=='unity' and 'unity.exe' in [f.lower() for f in files]:
                p=Path(folder,next(f for f in files if f.lower()=='unity.exe')); found.append(str(p)); notify(str(p))
            elif kind=='project' and {'Assets','ProjectSettings'}.issubset(dirs):
                found.append(folder); notify(folder); dirs[:]=[]
    return list(dict.fromkeys(found))

def quick():
    roots=[Path(os.environ[k])/'Unity' for k in ('ProgramFiles','ProgramFiles(x86)') if k in os.environ]
    result=scan(roots); p=shutil.which('Unity.exe')
    return list(dict.fromkeys(result+([p] if p else [])))

def ps3(exe):
    return (Path(exe).parent/'Data'/'PlaybackEngines'/'PS3Support').is_dir()
