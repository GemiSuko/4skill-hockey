@echo off
chcp 65001 > nul

python -X utf8 -m pygbag --build main.py
if errorlevel 1 exit /b 1

python -c "p='build/web/index.html'; s=open(p,encoding='utf-8').read(); css='\n        #canvas, canvas.emscripten {\n            width: min(100vw, calc(100vh * 1200 / 720)) !important;\n            height: min(100vh, calc(100vw * 720 / 1200)) !important;\n            position: absolute !important;\n            inset: 0 !important;\n            margin: auto !important;\n        }\n    '; open(p,'w',encoding='utf-8').write(s.replace(chr(60)+'/style'+chr(62), css+chr(60)+'/style'+chr(62), 1)) if '#canvas, canvas.emscripten' not in s else None"

if not exist docs mkdir docs
copy /Y build\web\index.html docs\index.html > nul
copy /Y build\web\game_folder.apk docs\game_folder.apk > nul
if exist build\web\favicon.png copy /Y build\web\favicon.png docs\favicon.png > nul

echo ビルドと docs への反映が完了しました！