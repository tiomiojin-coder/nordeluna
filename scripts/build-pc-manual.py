"""Build the current local game without needing GitHub or an active game server."""
import argparse
import subprocess
import sys
from updater_core import ROOT

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--version',required=True)
parser.add_argument('--code',type=int,required=True)
args=parser.parse_args()
running=subprocess.run(['powershell','-NoProfile','-Command','@(Get-Process Game,RPGXP -ErrorAction SilentlyContinue).Count'],capture_output=True,text=True,check=True)
if int(running.stdout.strip()):
    raise SystemExit('Salve e feche o RPG Maker XP e o jogo antes de gerar o instalador.')
if args.code<1:raise SystemExit('Use um numero de versao positivo e crescente.')
subprocess.run([sys.executable,str(ROOT/'scripts/build-pc-installer.py'),'--version',args.version,'--code',str(args.code)],cwd=ROOT,check=True)
print('Arquivos prontos em:',ROOT/'build/pc')
