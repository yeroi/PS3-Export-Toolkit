# PS3 Export Toolkit v3

Windows Python toolkit for Unity PS3 submission assets. Install Python 3.10+ and run `Install.bat`. Open `Start.bat` for the terminal menu or `GUI.bat` for the original graphical editor.

## Commands

```bat
Start.bat --help
Start.bat --lang es
Start.bat --import "C:\Games\MyGame"
Start.bat --list-projects
Start.bat --project "C:\Games\MyGame" --background "C:\Images\background.jpg"
Start.bat --icon "C:\Images\icon.png" --mode pad --icon-size 320 176
Start.bat --audio "C:\Music\song.mp3" --encoder "C:\Tools\at3tool.exe"
Start.bat --check
Start.bat --new-project "C:\Games\NewGame" --unity "C:\Unity\Editor\Unity.exe"
```

Images use Pillow; defaults are 1920x1080 and 320x176, configurable in CLI. Existing assets are backed up outside Assets; .meta files are untouched. Audio conversion requires FFmpeg and a separately supplied compatible ATRAC encoder. Encoder arguments and console compatibility require local testing. The CLI menu supports 12 languages; diagnostics and commands are English. The legacy GUI is Spanish and retains project discovery, configuration editing and image/audio conversion. No Unity build or PKG signing is included. Windows and PS3 testing is pending.

## Version 4 desktop interface

Install with `Install.bat`, then double-click `Start.bat` to launch the PySide6 desktop interface without a console. `Start.bat --cli` opens the interactive terminal menu; other arguments are passed to the CLI. `Start.bat --scan-unity D:\` searches a drive for Unity.exe. The desktop can scan drives, locate an editor manually, import projects, launch Unity and convert submission assets. The PS3Support indicator is a folder heuristic, not a license or build check. Image dimensions default to 1920x1080 and 320x176; custom dimensions are available. The legacy package configuration editor remains separate. Twelve languages cover core menu actions; other desktop labels and diagnostics are English. External ATRAC encoding requires a compatible encoder and FFmpeg. No Unity or console build is performed by this toolkit.
