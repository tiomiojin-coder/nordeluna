"""Restore the fitted battler scale after recall, without changing saves or other scripts."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import re
import shutil
import subprocess

from plugin_tools import DEFAULT_GAME, ROOT, Ruby


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    path = DEFAULT_GAME / 'Data/Scripts.rxdata'
    raw = path.read_bytes()
    ruby = Ruby()
    source = ruby.evaluate('require "zlib"; $bundle=Marshal.load([%s].pack("H*")); $index=$bundle.index{|v|v[1]=="Battle_Scene_Objects"}; Zlib::Inflate.inflate($bundle[$index][2])' % json.dumps(raw.hex()))
    # Normalize line endings for matching while preserving the actual file format.
    normalized = source.replace('\r\n', '\n').replace('\r', '\n')
    pattern = r'    if scale < 1\.0 \|\| @full_base_scaled\n(?:\s*\n)*      self.zoom_x = self.zoom_y = scale\n(?:\s*\n)*      @full_base_scaled = scale < 1\.0\n(?:\s*\n)*    end'
    fixed, count = re.subn(pattern, '    # Recall leaves zoom at zero; every new bitmap must restore its fitted scale.\n    self.zoom_x = self.zoom_y = scale\n    @full_base_scaled = scale < 1.0', normalized)
    if count != 1:
        raise RuntimeError('Expected exactly one fitted-scale block; no files changed.')
    start = normalized.index('  def pbFitPlayerBattleBase')
    end = normalized.index('  def setPokemonBitmap', start)
    old_method = normalized[start:end]
    new_method = fixed[start:fixed.index('  def setPokemonBitmap', start)]
    setup = '''
class Graphics; def self.width;512;end;end
module Battle;class Scene
  PLAYER_SINGLE_PLATFORM_DROP=0
  def self.pbBattlerPosition(*);[144,248];end
end;end
class ScaleFixture
  attr_accessor :bitmap,:zoom_x,:zoom_y,:x,:y,:ox,:oy
  def initialize(side=1,height=40)
    @index=0;@sideSize=side;@spriteX=144;@spriteY=248
    self.bitmap=Struct.new(:width,:height).new(40,height)
    def bitmap.get_pixel(*);Struct.new(:alpha).new(255);end
    self.ox=20;self.oy=height;self.zoom_x=self.zoom_y=1.0
  end
  def findBottom(b);b.height-1;end
  def foe!;@index=1;end
end
'''
    ruby.evaluate(setup + '\nclass ScaleFixture\n' + old_method + '\nend; "ready"')
    reproduced = ruby.evaluate('s=ScaleFixture.new;s.pbFitPlayerBattleBase;s.zoom_x=s.zoom_y=0;s.pbFitPlayerBattleBase;raise "Not reproduced" unless s.zoom_x==0;"PASS: reproduced invisible sprite after recall"')
    print(reproduced)
    ruby.evaluate('class ScaleFixture\n' + new_method + '\nend; "ready"')
    print(ruby.evaluate('''
[1,2,3].each do |side|
  s=ScaleFixture.new(side);s.pbFitPlayerBattleBase;expected=s.zoom_x
  5.times do
    s.zoom_x=s.zoom_y=0;s.pbFitPlayerBattleBase
    raise "Recall scale not restored" unless s.zoom_x==expected && s.zoom_y==expected && expected>0
  end
end
s=ScaleFixture.new(1,600);s.pbFitPlayerBattleBase;raise "Large sprite not fitted" unless s.zoom_x>0 && s.zoom_x<1
s.bitmap=Struct.new(:width,:height).new(40,40);s.oy=40;s.instance_variable_set(:@full_base_foot,nil);s.instance_variable_set(:@full_base_top,nil);s.instance_variable_set(:@full_base_horizontal,nil)
s.zoom_x=s.zoom_y=0;s.pbFitPlayerBattleBase;raise "Large-to-small switch failed" unless s.zoom_x==1.0
s.foe!;s.zoom_x=0.37;s.pbFitPlayerBattleBase;raise "Enemy scale changed" unless s.zoom_x==0.37
"PASS: repeated switches, singles/doubles/triples, large-to-small sprites, enemy unchanged"
'''))
    output = ROOT / 'build/battle-switch-scale'
    output.mkdir(parents=True, exist_ok=True)
    # Apply only the matching block in the original byte content, leaving all other scripts intact.
    original_block = re.search(pattern, normalized)[0]
    compact = lambda value: value.replace('\r', '').replace('\n\n', '\n')
    # Ruby source has CRCRLF in some edited sections; identify the block using whitespace.
    native_pattern = r'    if scale < 1\.0 \|\| @full_base_scaled\s+self.zoom_x = self.zoom_y = scale\s+@full_base_scaled = scale < 1\.0\s+end'
    replacement = re.search(r'    # Recall leaves.*?@full_base_scaled = scale < 1.0', fixed, re.S)[0]
    native_fixed, count = re.subn(native_pattern, lambda _: replacement, source)
    assert count == 1
    packed = ruby.evaluate('$before=$bundle.map{|v|v.dup};$entry=$bundle[$index].dup;$entry[2]=Zlib::Deflate.deflate([%s].pack("H*"));$bundle[$index]=$entry;raise "Other scripts changed" unless $before.each_with_index.all?{|v,i|i==$index || v==$bundle[i]};Marshal.dump($bundle).unpack1("H*")' % json.dumps(native_fixed.encode('utf-8').hex()))
    prepared = bytes.fromhex(packed)
    (output / 'Scripts.rxdata').write_bytes(prepared)
    (output / 'Battle_Scene_Objects.rb').write_text(native_fixed, encoding='utf-8')
    if args.install:
        check = subprocess.run(['powershell','-NoProfile','-Command','@(Get-Process Game,RPGXP -ErrorAction SilentlyContinue).Count'], capture_output=True, text=True, check=True)
        if int(check.stdout.strip()):
            raise RuntimeError('Save and close RPG Maker XP and the game before installation.')
        if path.read_bytes() != raw:
            raise RuntimeError('Game scripts changed during preparation; retry.')
        backup = DEFAULT_GAME / 'Plugins/.backups' / ('battle-switch-scale-' + datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        backup.mkdir(parents=True)
        shutil.copy2(path, backup / path.name)
        temporary = path.with_suffix('.rxdata.scale-tmp')
        temporary.write_bytes(prepared)
        temporary.replace(path)
        assert hashlib.sha256(path.read_bytes()).digest()==hashlib.sha256(prepared).digest()
        print('Installed with backup:', backup)
    else:
        print('Prepared locally; not installed or published.')


if __name__ == '__main__':
    main()
