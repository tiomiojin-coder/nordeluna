module NordelunaOnline
  module OnlineUI
    class << self
      def connection_badge
        case MapChannel.instance_variable_get(:@connection_state)
        when :connected then ['Conectado',[100,218,171]]
        when :connecting,:reconnecting then ['Reconectando',[244,190,102]]
        else ['Offline',[156,167,180]]
        end
      end

      # Pixel-drawn icons stay sharp and do not depend on an emoji font.
      def card_icon(bitmap,kind,x,y)
        c=color(:ACCENT)
        case kind
        when :plaza
          bitmap.fill_rect(x+10,y+4,4,24,c);bitmap.fill_rect(x+2,y+24,24,3,c)
          bitmap.fill_rect(x+4,y+7,18,3,c);bitmap.fill_rect(x+8,y+1,8,4,c)
        when :battle
          6.times { |n| bitmap.fill_rect(x+3+n*3,y+3+n*3,4,4,c);bitmap.fill_rect(x+21-n*3,y+3+n*3,4,4,c) }
          bitmap.fill_rect(x+1,y+20,9,3,c);bitmap.fill_rect(x+18,y+20,9,3,c)
        when :friends
          [1,17].each { |dx| bitmap.fill_rect(x+dx+2,y+3,7,8,c);bitmap.fill_rect(x+dx,y+14,12,11,c) }
        when :shop
          bitmap.fill_rect(x+3,y+9,23,17,c);bitmap.fill_rect(x+8,y+2,13,3,c)
          bitmap.fill_rect(x+8,y+3,3,9,c);bitmap.fill_rect(x+18,y+3,3,9,c)
        end
      end

      def home_bounds
        scale=[1.0,Graphics.width/512.0,Graphics.height/384.0].min
        width,height=(512*scale).round,(384*scale).round
        [(Graphics.width-width)/2,(Graphics.height-height)/2,width,height]
      end

      def home_rectangles(width,height)
        scale=[width/512.0,height/384.0].min
        cards=4.times.map { |i| [24+(i%2)*238,72+(i/2)*116,226,104] }
        buttons=4.times.map { |i| [24+i*119,312,107,40] }
        (cards+buttons).map { |r| r.map { |n| (n*scale).round } }
      end

      def home_selection(selected,direction)
        case direction
        when :up
          selected>=4 ? 2+(selected-4)/2 : selected>=2 ? selected-2 : 4+selected*2
        when :down
          selected<2 ? selected+2 : selected<4 ? 4+(selected-2)*2 : (selected-4)/2
        else
          selected<4 ? selected^1 : 4+(selected-4+(direction==:left ? -1 : 1))%4
        end
      end

      def home_artwork_bounds
        return @home_artwork_bounds if @home_artwork_bounds
        path='Plugins/Nordeluna Online/assets/home-artwork.json'
        @home_artwork_bounds=File.file?(path) ? JSON.parse(File.binread(path)).fetch('bounds',{}) : {}
      rescue StandardError
        @home_artwork_bounds={}
      end

      def home_icon(bitmap,kind,x,y,size)
        name='home-icon-'+kind.to_s;crop=home_artwork_bounds[name]
        width=height=size
        if crop
          factor=[size.to_f/crop[2],size.to_f/crop[3]].min
          width,height=(crop[2]*factor).round,(crop[3]*factor).round
        end
        art=asset(name,width,height,crop)
        if art
          bitmap.blt(x+(size-width)/2,y+(size-height)/2,art,Rect.new(0,0,width,height))
        else
          card_icon(bitmap,kind,x+(size-28)/2,y+(size-28)/2)
        end
      end

      def home_text(bitmap,value,x,y,width,height,size,rgb,align=0)
        bitmap.font.size=size;bitmap.font.color=Color.new(*rgb)
        bitmap.draw_text(x,y,width,height,ChatPanel.fit(bitmap,value.to_s,width),align)
      end

      def draw_home_cards(bitmap,selected)
        width,height=bitmap.width,bitmap.height;scale=[width/512.0,height/384.0].min
        n=proc { |value| (value*scale).round }
        bitmap.clear;bitmap.fill_rect(0,0,width,height,Color.new(8,18,34,245))
        background=asset('home-background',width,height)
        bitmap.blt(0,0,background,Rect.new(0,0,width,height)) if background
        home_text(bitmap,'ONLINE',n.call(36),n.call(20),n.call(180),n.call(24),n.call(20),[246,251,255])
        home_text(bitmap,NordelunaOnline.nickname,n.call(36),n.call(44),n.call(258),n.call(22),n.call(14),[30,55,84])
        status,rgb=connection_badge
        bitmap.fill_rect(n.call(304),n.call(51),n.call(6),n.call(6),Color.new(*rgb))
        home_text(bitmap,status,n.call(316),n.call(43),n.call(86),n.call(23),n.call(11),[36,65,94])
        draw_coin(bitmap,n.call(402),n.call(44),n.call(20))
        balance=LunaEconomy.snapshot ? LunaEconomy.snapshot['balance'] : '--'
        home_text(bitmap,"#{balance} LC",n.call(426),n.call(43),n.call(60),n.call(24),n.call(12),[32,56,83],2)
        labels=['Praça','Batalhas','Amigos','Loja','Chat','Conexão','Mais','Voltar']
        notes=[MapChannel.active? ? "#{MapChannel.members} na sala" : 'Entrar na praça','Buscar partida',
          Friends.badge>0 ? "#{Friends.badge} avisos" : 'Ver meus amigos',LunaEconomy.pending ? 'Compra pendente' : 'Itens e roupas']
        home_rectangles(width,height).each_with_index do |r,i|
          x,y,w,h=r;active=selected==i
          art=asset(active ? 'home-button-selected' : 'home-button-normal',w,h)
          if art
            bitmap.blt(x,y,art,Rect.new(0,0,w,h))
          else
            ChatPanel.box(bitmap,x,y,w,h,Color.new(*(active ? [29,65,83] : [18,35,51])))
            bitmap.fill_rect(x,y,n.call(3),h,Color.new(249,211,117)) if active
          end
          text_color=active ? [255,232,165] : [241,248,255]
          if i<4
            home_icon(bitmap,[:plaza,:battle,:friends,:shop][i],x+n.call(14),y+n.call(22),n.call(60))
            home_text(bitmap,labels[i],x+n.call(88),y+n.call(29),w-n.call(102),n.call(27),n.call(19),text_color)
            home_text(bitmap,notes[i],x+n.call(88),y+n.call(59),w-n.call(102),n.call(26),n.call(12),[193,222,242])
          else
            home_text(bitmap,labels[i],x+n.call(9),y+n.call(12),w-n.call(18),h-n.call(12),n.call(14),text_color,1)
          end
        end
      end

      def home_cards
        previous=$game_temp.in_menu;scene=$scene
        @depth=(@depth || 0)+1;entered=true;$game_temp.in_menu=true;ChatPanel.hide
        left,top,width,height=home_bounds
        screen=ChatPanel.create_sprite(width,height);screen.x=left;screen.y=top;screen.z=96000+@depth
        rectangles=home_rectangles(width,height)
        selected=0;signature=nil;touch=nil
        loop do
          Graphics.update;Input.update
          return 11 if $scene!=scene || Input.trigger?(Input::BACK)
          selected=home_selection(selected,:up) if Input.trigger?(Input::UP)
          selected=home_selection(selected,:down) if Input.trigger?(Input::DOWN)
          selected=home_selection(selected,:left) if Input.trigger?(Input::LEFT)
          selected=home_selection(selected,:right) if Input.trigger?(Input::RIGHT)
          activated=Input.trigger?(Input::USE)
          point=pointer;local=point && [point[0]-left,point[1]-top]
          touch={origin:local,dragged:false} if pointer_start? && local
          if touch && local
            touch[:dragged]=true if (local[0]-touch[:origin][0]).abs>=8 || (local[1]-touch[:origin][1]).abs>=8
          end
          if touch && !pointer_down?
            if local && !touch[:dragged]
              hit=rectangles.index { |r| ChatPanel.inside?(local,r) && ChatPanel.inside?(touch[:origin],r) }
              if hit;selected=hit;activated=true;end
            end
            touch=nil
          end
          return [0,6,1,12,5,9,:more,11][selected] if activated && selected!=6
          return SocialHub.more if activated && selected==6
          state=[selected,connection_badge,Friends.badge,MapChannel.members,LunaEconomy.pending,Gifts.pending!=nil,NordelunaOnline.nickname,
            LunaEconomy.snapshot && LunaEconomy.snapshot['balance']]
          next if signature==state
          draw_home_cards(screen.bitmap,selected)
          signature=state
        end
      ensure
        if entered
          ChatPanel.dispose_sprite(screen);$game_temp.in_menu=previous if $game_temp
          @depth=[(@depth || 1)-1,0].max;Input.update
        end
      end
    end
  end
end
