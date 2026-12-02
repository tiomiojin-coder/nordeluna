"""Verify retired Phone apps against the installed core, without writing saves."""
from pathlib import Path
from plugin_tools import DEFAULT_GAME,ROOT,Ruby

ruby=Ruby()
ruby.load_source((DEFAULT_GAME/'Plugins/Nordeluna Phone/001_NordelunaPhone.rb').read_text(encoding='utf-8-sig'),'actual Phone core')
ruby.load_source('''
module MenuHandlers
  HANDLERS={pause_menu:{messages:{},missions:{},music:{},nordeluna_online:{}}}
  def self.remove(menu,key);HANDLERS[menu].delete(key);end
end
$PokemonGlobal=Object.new
$PokemonGlobal.instance_variable_set(:@nordeluna_phone_messages,[{text:'Old message',read:false}])
$PokemonGlobal.instance_variable_set(:@nordeluna_phone_missions,[{id:'old',completed:false}])
$PokemonGlobal.instance_variable_set(:@nordeluna_phone_notifications,{messages:3,missions:2,music:1})
$original_phone_fields=Marshal.dump($PokemonGlobal)
def NordelunaPhone.play_sound(*args);$phone_sounds=($phone_sounds || 0)+1;end
''','legacy save and handlers')
ruby.load_source((ROOT/'game-plugins/Nordeluna Phone/010_RemovedApps.rb').read_text(encoding='utf-8'),'removed apps')
print(ruby.evaluate('''
def verify(value,message);raise message unless value;end
[:messages,:missions].each do |key|
  verify(!MenuHandlers::HANDLERS[:pause_menu].key?(key),'Retired app remains in pause menu')
  verify(!NordelunaPhone::HOME_ORDER.include?(key),'Retired app remains in home order')
  verify(NordelunaPhone.notification_count(key)==0,'Legacy badge remains visible')
  verify(!NordelunaPhone.notifications.key?(key),'Legacy notification remains active')
  NordelunaPhone.notify(key)
end
NordelunaPhone.send_message('NPC','Ignored')
NordelunaPhone.add_mission('new','Ignored')
NordelunaPhone.complete_mission('old')
NordelunaPhone.set_mission_progress('old',5)
verify(NordelunaPhone.messages.empty? && NordelunaPhone.missions.empty?,'Retired data still exposed')
verify(!NordelunaPhone.open_messages && !NordelunaPhone.open_missions,'Retired scene opened')
verify(($phone_sounds || 0)==0,'Retired apps played a sound')
verify(Marshal.dump($PokemonGlobal)==$original_phone_fields,'Existing save fields were modified')
verify(MenuHandlers::HANDLERS[:pause_menu].key?(:music) && MenuHandlers::HANDLERS[:pause_menu].key?(:nordeluna_online),'Unrelated menu removed')
NordelunaPhone.notify(:music)
verify(NordelunaPhone.notification_count(:music)==2 && $phone_sounds==1,'Other notifications stopped working')
'PASS: messages/missions removed, legacy events harmless, save data and other apps preserved.'
'''))
