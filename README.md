# PS3 Export Toolkit v2

Herramienta Python/Tkinter para preparar Assets/PS3 Submission Package en Unity.

## Windows
Instala Python 3.10+, ejecuta Install.bat y Start.bat. En el primer inicio pregunta dónde guardas proyectos. También lee registros locales de Unity Hub y, cuando existen, proyectos recientes del editor 5.x. Importa carpetas manualmente o crea proyectos con Unity.exe. Guarda recientes en LOCALAPPDATA.

Edita XML y DLC, convierte PNG a 1920x1080 y 320x176, y conserva .meta. Audio: importa AT3 o selecciona FFmpeg y at3tool compatible con los argumentos -e -br 96. No incluye codificadores propietarios. Las dimensiones y opciones del codificador deben verificarse con tu exportador. No compila ni exporta PKG. Copias de seguridad fuera de Assets.

## GitHub
Desde esta carpeta: git init, git add ., git commit -m "Initial release", git branch -M main, git remote add origin https://github.com/yeroi/PS3-Export-Toolkit.git, git push -u origin main.
"# PS3-Export-Toolkit" 
