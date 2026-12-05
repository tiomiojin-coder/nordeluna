@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Gerar e publicar o jogo atual para PC e Android no GitHub.
echo Salve e feche o RPG Maker XP e o jogo antes de continuar.
pause
python scripts/publish-manual-downloads.py
pause
