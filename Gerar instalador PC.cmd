@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Salve e feche o jogo e o RPG Maker XP antes de continuar.
set /p "NORDELUNA_PC_VERSION=Versao do instalador (exemplo 1.3.6): "
set /p "NORDELUNA_PC_CODE=Numero crescente da versao (exemplo 136): "
python scripts/build-pc-manual.py --version "%NORDELUNA_PC_VERSION%" --code "%NORDELUNA_PC_CODE%"
pause
