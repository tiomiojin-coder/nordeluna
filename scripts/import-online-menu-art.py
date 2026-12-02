"""Import user artwork verbatim; crop/scale are applied by the game's renderer."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.cache/map-render-lib'))
from PIL import Image

FILES={'MENU ONLINE.png':'home-background.png','BOTAO.png':'home-button-normal.png','BOTAO 2.png':'home-button-selected.png',
       'PRAÇA.png':'home-icon-plaza.png','ESPADAS.png':'home-icon-battle.png','2 TREINADORES.png':'home-icon-friends.png','SACOLA.png':'home-icon-shop.png',
       'moeda.png':'luna-coin.png'}

def import_art(source):
    destination=ROOT/'game-plugins/Nordeluna Online/assets'
    for name in FILES:
        with Image.open(source/name) as image:image.verify()
    destination.mkdir(parents=True,exist_ok=True);bounds={}
    for name,target in FILES.items():
        shutil.copy2(source/name,destination/target)
        if target.startswith('home-icon-') or target=='luna-coin.png':
            with Image.open(source/name) as image:
                alpha=image.convert('RGBA').getchannel('A')
                box=alpha.point(lambda value:255 if value>=32 else 0).getbbox()
                if box:
                    x,y,right,bottom=box;x=max(0,x-8);y=max(0,y-8);right=min(image.width,right+8);bottom=min(image.height,bottom+8)
                    bounds[target[:-4]]=[x,y,right-x,bottom-y]
    (destination/'home-artwork.json').write_text(json.dumps(dict(bounds=bounds),indent=2)+'\n',encoding='utf-8')
    print('Imported eight original PNGs; icon and coin crop metadata prepared. Original files unchanged.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',type=Path,required=True)
    import_art(parser.parse_args().source)
