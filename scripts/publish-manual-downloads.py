"""Publish full PC/Android downloads to GitHub Releases without Discloud."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
import updater_core as core


def run(*args):
    return subprocess.run(args,cwd=core.ROOT,check=True,text=True,capture_output=True).stdout.strip()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only',action='store_true',help='Validate prerequisites without changing or publishing files')
    args=parser.parse_args()
    for folder in [core.ROOT/'.cache/git-tools/runtime/cmd',Path(r'C:\Program Files\GitHub CLI')]:
        os.environ['PATH']=str(folder)+os.pathsep+os.environ['PATH']
    if not shutil.which('git') or not shutil.which('gh'):raise SystemExit('Instale Git e GitHub CLI.')
    run('gh','api','user','--jq','.login')
    if run('powershell','-NoProfile','-Command','@(Get-Process Game,RPGXP -ErrorAction SilentlyContinue).Count')!='0':raise SystemExit('Salve e feche o jogo e o RPG Maker XP.')
    if core.git('status','--porcelain'):raise SystemExit('Ha alteracoes no codigo do port sem commit. Finalize-as antes de publicar. Alteracoes na pasta do jogo sao permitidas.')
    core.git('fetch','origin','main')
    if core.git('rev-parse','HEAD')!=core.git('rev-parse','origin/main'):raise SystemExit('Sincronize os commits locais com origin/main antes de publicar.')
    for workflow in [core.WORKFLOW,'nordeluna-pc.yml']:
        rows=json.loads(run('gh','run','list','--repo',core.REPOSITORY,'--workflow',workflow,'--limit','10','--json','status'))
        if any(row['status']!='completed' for row in rows):raise SystemExit('Ja existe uma build em andamento.')
    android_path=core.ROOT/'.github/workflows'/core.WORKFLOW
    pc_path=core.ROOT/'.github/workflows/nordeluna-pc.yml'
    patch_path=core.ROOT/'android/nordeluna.patch'
    android=android_path.read_text(encoding='utf-8');pc=pc_path.read_text(encoding='utf-8');patch=patch_path.read_text(encoding='utf-8')
    old_android=re.search(r'\+\s*versionName "([0-9.]+)"',patch)[1]
    old_pc=re.search(r'--version ([0-9.]+)',pc)[1]
    def bump(v):
        parts=v.split('.');parts[-1]=str(int(parts[-1])+1);return '.'.join(parts)
    new_android,new_pc=bump(old_android),bump(old_pc)
    code=int(re.search(r'--code (\d+)',pc)[1])+1
    print('Proxima publicacao: PC '+new_pc+' / Android '+new_android,flush=True)
    if args.prepare_only:return
    stage=core.ROOT/'.cache/manual-downloads'/str(time.time_ns());stage.mkdir(parents=True)
    for source in (android_path,pc_path,patch_path):
        shutil.copy2(source,stage/source.name)
    archive=stage/'game.zip'
    digest=core.package_game(core.DEFAULT_GAME,archive,threading.Event(),lambda kind,msg:print(msg,flush=True) if kind=='log' else None)
    patch,android,_=core.new_release_text(patch,android,digest)
    parts=stage/'parts';parts.mkdir();core.install_package(archive,digest,parts)
    assets=core.ROOT/'game-assets';backup=stage/'previous-assets';backup.mkdir()
    for p in assets.glob('game-assets.zip.part[0-9][0-9][0-9]'):
        shutil.copy2(p,backup/p.name);p.unlink()
    shutil.copy2(assets/'sha256.txt',backup/'sha256.txt')
    for p in parts.iterdir():shutil.copy2(p,assets/p.name)
    note='docs/release-'+new_android+'.md'
    android=android.replace(old_android,new_android)
    pc=pc.replace('docs/release-'+old_android+'.md',note).replace(old_pc,new_pc)
    pc=re.sub(r'--code \d+','--code '+str(code),pc)
    pc=re.sub(r'docs/release-[0-9.]+\.md',note,pc)
    patch_path.write_text(patch.replace(old_android,new_android),encoding='utf-8',newline='\n')
    android_path.write_text(android,encoding='utf-8',newline='\n');pc_path.write_text(pc,encoding='utf-8',newline='\n')
    (core.ROOT/note).write_text('Atualizacao completa do jogo para PC e Android.\n\nOnline depende de servidor ativo.\n',encoding='utf-8')
    core.git('add','--','game-assets','android/nordeluna.patch','.github/workflows/'+core.WORKFLOW,'.github/workflows/nordeluna-pc.yml',note)
    core.git('commit','-m','Publish PC '+new_pc+' and Android '+new_android)
    run('git','-c','pack.window=0','push','origin','main')
    run('gh','workflow','run','nordeluna-pc.yml','--repo',core.REPOSITORY,'--ref','main')
    print('Builds enviadas! Acompanhe: https://github.com/'+core.REPOSITORY+'/actions',flush=True)
    print('Quando terminarem, os arquivos aparecerao em https://github.com/'+core.REPOSITORY+'/releases',flush=True)


if __name__=='__main__':main()
