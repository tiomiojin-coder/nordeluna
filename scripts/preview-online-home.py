"""Headless layout preview from the actual Ruby drawing calls, not a device screenshot."""
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'.cache/map-render-lib'))
from PIL import Image,ImageDraw,ImageFont
from plugin_tools import DEFAULT_GAME

assets=ROOT/'game-plugins/Nordeluna Online/assets'
paths={'Plugins/Nordeluna Online/assets/'+p.name:p for p in assets.glob('*.png')}
dimensions={name:list(Image.open(path).size) for name,path in paths.items()}
font_path=DEFAULT_GAME/'Fonts/power green.ttf'
fonts={size:ImageFont.truetype(str(font_path),size) for size in range(8,33)}
characters=''.join(chr(n) for n in range(32,256))+'…'
metrics={str(size):{c:round(font.getlength(c)*64) for c in characters} for size,font in fonts.items()}
runtime=runpy.run_path(str(ROOT/'scripts/test-online-runtime.py'));ruby=runtime['ruby']
def evaluate(source):
    import ctypes
    state=ctypes.c_int();value=ctypes.c_size_t(ruby.rb_eval_string_protect(source.encode('utf-8'),ctypes.byref(state)))
    if state.value:
        return_code=ctypes.c_int();error=ctypes.c_size_t(ruby.rb_eval_string_protect(b'$!.full_message',ctypes.byref(return_code)))
        raise RuntimeError(ruby.rb_string_value_cstr(ctypes.byref(error)).decode('utf-8'))
    return ruby.rb_string_value_cstr(ctypes.byref(value)).decode('utf-8')
def variable(name,value):
    raw=json.dumps(value,ensure_ascii=False).encode().hex()
    evaluate('$'+name+'=NordelunaOnline::JSON.parse(["'+raw+'"].pack("H*").force_encoding("UTF-8"));"OK"')
variable('render_images',dimensions);variable('render_metrics',metrics)
variable('render_bounds',(assets/'home-artwork.json').read_text(encoding='utf-8'))
evaluate('''
class Color
  attr_reader :components
  def initialize(*values);@components=values;end
end
RenderFont=Struct.new(:size,:color)
Rect=Struct.new(:x,:y,:width,:height) unless defined?(Rect)
class Bitmap
  attr_reader :width,:height
  attr_accessor :font
  def initialize(width,height=nil)
    @path=width if width.is_a?(String)
    @width,@height=@path ? $render_images.fetch(@path) : [width,height]
    @commands=[];@font=RenderFont.new(16,Color.new(255,255,255));@disposed=false
  end
  def export;{'path'=>@path,'width'=>@width,'height'=>@height,'commands'=>@commands};end
  def clear;@commands.clear;end
  def dispose;@disposed=true;end
  def disposed?;@disposed;end
  def rect(r);[r.x,r.y,r.width,r.height];end
  def fill_rect(x,y,w,h,color);@commands<<['fill',[x,y,w,h],color.components];end
  def text_size(text)
    m=$render_metrics.fetch(font.size.to_s)
    Struct.new(:width,:height).new((text.to_s.each_char.sum { |c| m.fetch(c,8*64) }/64.0).ceil,font.size)
  end
  def draw_text(x,y,w,h,text,align=0);@commands<<['text',[x,y,w,h],text.to_s,font.size,font.color.components,align];end
  def blt(x,y,source,r);@commands<<['image',[x,y,r.width,r.height],source.export,rect(r)];end
  def stretch_blt(destination,source,r);@commands<<['image',rect(destination),source.export,rect(r)];end
end
module RenderAssetFiles
  def file?(path);$render_images.key?(path) || path.end_with?('/home-artwork.json') || super;end
  def binread(path,*args);path.end_with?('/home-artwork.json') ? $render_bounds : super;end
end
File.singleton_class.prepend(RenderAssetFiles)
NordelunaOnline::OnlineUI.instance_variable_set(:@art,{})
NordelunaOnline::OnlineUI.instance_variable_set(:@home_artwork_bounds,nil)
$PokemonGlobal.nordeluna_online_nickname='OliveiraBigBoss'
NordelunaOnline::MapChannel.instance_variable_set(:@connection_state,:connected)
NordelunaOnline::MapChannel.instance_variable_set(:@token,'preview-only')
NordelunaOnline::MapChannel.instance_variable_set(:@members,12)
NordelunaOnline::LunaEconomy.instance_variable_set(:@snapshot,{'balance'=>1250})
NordelunaOnline::LunaEconomy.instance_variable_set(:@snapshot_server,NordelunaOnline.server)
'OK'
''')
evaluate('$render_errors=[];$render_trace=TracePoint.new(:raise) { |event| $render_errors<<event.raised_exception.message };$render_trace.enable;"OK"')

def rgba(values):return tuple(values[:3])+((values[3] if len(values)>3 else 255),)
def render(node):
    if node['path']:return Image.open(paths[node['path']]).convert('RGBA')
    image=Image.new('RGBA',(node['width'],node['height']))
    for command in node['commands']:
        kind,rect,*args=command;x,y,w,h=rect
        if w<=0 or h<=0:continue
        if kind=='fill':ImageDraw.Draw(image).rectangle((x,y,x+w-1,y+h-1),fill=rgba(args[0]))
        elif kind=='image':
            source=render(args[0]);sx,sy,sw,sh=args[1]
            source=source.crop((sx,sy,sx+sw,sy+sh)).resize((w,h),Image.Resampling.LANCZOS)
            image.alpha_composite(source,(x,y))
        elif kind=='text':
            text,size,color,align=args;font=fonts[size]
            layer=Image.new('RGBA',(w,h));draw=ImageDraw.Draw(layer)
            tw=font.getlength(text);bbox=font.getbbox(text);th=bbox[3]-bbox[1]
            tx=(w-tw)/2 if align==1 else w-tw if align==2 else 0
            draw.text((tx,(h-th)/2),text,font=font,fill=rgba(color),anchor='lt')
            image.alpha_composite(layer,(x,y))
    return image

output=ROOT/'build/online-menu-preview';output.mkdir(parents=True,exist_ok=True)
for selected,label in [(0,'praca'),(3,'loja'),(5,'conexao')]:
    data=json.loads(evaluate('b=Bitmap.new(512,384);NordelunaOnline::OnlineUI.draw_home_cards(b,'+str(selected)+');NordelunaOnline::JSON.dump(b.export)'))
    result=render(data);result.save(output/('menu-'+label+'-512.png'))
    result.resize((1024,768),Image.Resampling.NEAREST).save(output/('menu-'+label+'-1024.png'))
data=json.loads(evaluate('''b=Bitmap.new(424,344);NordelunaOnline::OnlineUI.draw_choices(b,'Mais do Online','Escolha uma opcao',
  ['Presentes','Missoes e comunidade','Jogadores proximos','Emotes','Meu perfil','Atualizacoes','Voltar'],4,0,5);
  NordelunaOnline::JSON.dump(b.export)'''))
render(data).resize((848,688),Image.Resampling.NEAREST).save(output/'menu-mais-848.png')
data=json.loads(evaluate('''
module PreviewNoNetwork;def update;end;end
NordelunaOnline::MapChannel.singleton_class.prepend(PreviewNoNetwork)
$hub_frames=[{keys:[Input::BACK]}]
NordelunaOnline::ChatPanel.modal_loop(:diagnostic)
NordelunaOnline::JSON.dump($chat_sprites.last.bitmap.export)
'''))
render(data).resize((816,632),Image.Resampling.NEAREST).save(output/'menu-diagnostico-816.png')
print('Layout previews:',output)
errors=json.loads(evaluate('$render_trace.disable;NordelunaOnline::JSON.dump($render_errors.uniq)'))
if errors:raise RuntimeError('Preview artwork failed: '+str(errors))
print('PASS: original PNGs rendered through the actual Ruby asset loader.')
