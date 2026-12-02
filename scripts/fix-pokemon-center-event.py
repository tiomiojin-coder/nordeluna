"""Fix the two stale healing-machine event references on map 27. Local only."""
import argparse
import copy
from datetime import datetime
from pathlib import Path
import shutil
from rgss_map_tools import MapCodec,DEFAULT_GAME,ROOT

def fix(game,install=False):
    target=game/'Data/Map027.rxdata';original=target.read_bytes()
    codec=MapCodec(game);before=codec.read('Data/Map027.rxdata','center_map')
    events=before['events']
    if '4' in events:raise ValueError('Event 4 now exists; review before changing the healing sequence.')
    nurse=events['1'];machine=events['3']
    if (nurse['x'],nurse['y'])!=(24,23) or machine['name']!='Healing balls' or (machine['x'],machine['y'])!=(22,23):
        raise ValueError('The map was redesigned; review the healing-machine target first.')
    old='get_character(4).pattern = 0';new='get_character(3).pattern = 0'
    expected=copy.deepcopy(before);changed=[]
    for page_index,page in enumerate(expected['events']['1']['pages']):
        for command_index,command in enumerate(page['list']):
            if command['code']==355 and command['parameters']==[old]:
                command['parameters']=[new];changed.append((page_index,command_index))
    if len(changed)!=2:raise ValueError('Expected exactly two stale script calls; found '+str(len(changed)))
    codec.ruby.evaluate('''
raise 'Machine missing' unless $center_map.events[3]
count=0
$center_map.events[1].pages.each do |page|
  page.list.each do |command|
    if command.code==355 && command.parameters==['get_character(4).pattern = 0']
      command.parameters=['get_character(3).pattern = 0'];count+=1
    end
  end
end
raise 'Wrong change count' unless count==2
'OK'
''')
    output=ROOT/'build/map-fixes/center-27/Map027.rxdata'
    codec.dump('$center_map',output)
    after=codec.read(str(output),'verified_center')
    if after!=expected:raise ValueError('Unexpected change outside the two event script commands.')
    print('Verified: only event 1 script targets changed on pages:',[p+1 for p,_ in changed])
    if install:
        if target.read_bytes()!=original:raise ValueError('The editor changed the map; save, close and retry.')
        backup=game/'Plugins/.backups'/('center-map-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
        backup.mkdir(parents=True);shutil.copy2(target,backup/target.name)
        temporary=target.with_suffix('.rxdata.event-fix-tmp');temporary.write_bytes(output.read_bytes());temporary.replace(target)
        print('Installed. Original map backup:',backup/target.name)
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--game',type=Path,default=DEFAULT_GAME);parser.add_argument('--install',action='store_true')
    args=parser.parse_args();print(fix(args.game,args.install))
