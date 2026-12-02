module NordelunaOnline
  # One visual language and one input loop for touch, keyboard and controllers.
  module OnlineUI
    BACKGROUND = [9,20,33,248].freeze
    ACCENT = [22,85,123].freeze
    TEXT = [30,55,84].freeze
    MUTED = [65,88,112].freeze
    STATES = {"available"=>["Disponivel",[100,218,171]], "busy"=>["Ocupado",[244,190,102]],
              "battle"=>["Em batalha",[238,137,134]], "trade"=>["Em troca",[169,164,240]]}.freeze
    class << self
      def modal?; (@depth || 0)>0; end
      def color(key); Color.new(*const_get(key)); end
      def asset(name,width,height,crop=nil)
        @art ||= {}
        key=[name,width,height,crop]
        return @art[key] if @art.key?(key)
        @art[key]=nil
        path="Plugins/Nordeluna Online/assets/#{name}.png"
        return unless File.file?(path)
        source=Bitmap.new(path)
        target=Bitmap.new(width,height)
        rect=crop ? Rect.new(*crop) : Rect.new(0,0,source.width,source.height)
        target.stretch_blt(Rect.new(0,0,width,height),source,rect)
        @art[key]=target
      rescue StandardError
        target.dispose if target && !target.disposed?
        nil
      ensure
        source.dispose if source && !source.disposed?
      end
      def draw_background(bitmap,width,height)
        bitmap.instance_variable_set(:@nordeluna_light_panel,true)
        bitmap.fill_rect(0,0,width,height,Color.new(8,18,34,245))
        art=asset('home-background',512,384)
        if art
          bitmap.stretch_blt(Rect.new(0,0,width,height),art,Rect.new(0,0,512,384))
        else
          ChatPanel.box(bitmap,0,0,width,height,Color.new(220,235,249))
        end
      end
      def draw_coin(bitmap,x,y,size=32)
        crop=home_artwork_bounds['luna-coin']
        w=h=size
        if crop
          factor=[size.to_f/crop[2],size.to_f/crop[3]].min
          w,h=(crop[2]*factor).round,(crop[3]*factor).round
        end
        art=asset('luna-coin',w,h,crop)
        bitmap.blt(x+(size-w)/2,y+(size-h)/2,art,Rect.new(0,0,w,h)) if art
      end
      def draw_button(bitmap,label,rectangle,active=false,size=16,align=1)
        x,y,width,height=rectangle
        art=asset(active ? 'home-button-selected' : 'home-button-normal',width,height)
        if art
          bitmap.blt(x,y,art,Rect.new(0,0,width,height))
        else
          ChatPanel.box(bitmap,x,y,width,height,Color.new(22,54,97))
        end
        bitmap.font.size=size
        bitmap.font.color=Color.new(*(active ? [255,232,165] : [241,248,255]))
        # RGSS font baselines sit high in shallow rectangles: leave top padding.
        padding=width<60 ? 3 : 12
        bitmap.draw_text(x+padding,y+8,width-padding*2,[height-8,22].max,ChatPanel.fit(bitmap,label,width-padding*2),align)
      end
      def draw_choices(bitmap,title,subtitle,options,selected,offset,count)
        width,height=bitmap.width,bitmap.height
        draw_background(bitmap,width,height)
        ChatPanel.text(bitmap,ChatPanel.fit(bitmap,title,width-80),22,28,width-80,19,color(:TEXT))
        subtitle_width=width-151
        bitmap.font.size=12
        ChatPanel.text(bitmap,ChatPanel.fit(bitmap,subtitle.to_s,subtitle_width),22,55,subtitle_width,12,color(:MUTED))
        draw_coin(bitmap,width-122,51,22)
        balance=defined?(LunaEconomy) && LunaEconomy.snapshot ? LunaEconomy.snapshot['balance'] : '--'
        ChatPanel.text(bitmap,"#{balance} LC",width-96,53,75,12,color(:TEXT))
        draw_button(bitmap,'X',[width-49,25,30,28],false,13)
        options.slice(offset,count).each_with_index do |label,i|
          draw_button(bitmap,label,[14,84+i*38,width-28,34],selected==offset+i,16,0)
        end
        maximum=[options.length-count,0].max
        if maximum>0
          track=count*38-5
          bitmap.fill_rect(width-9,86,2,track,Color.new(165,191,216))
          thumb=[track*count/options.length,12].max
          bitmap.fill_rect(width-9,86+(track-thumb)*offset/maximum,2,thumb,color(:ACCENT))
        end
        bitmap.font.size=11
        hint='Setas: escolher / Confirmar: abrir / Voltar: sair'
        ChatPanel.text(bitmap,ChatPanel.fit(bitmap,hint,width-40),20,height-48,width-40,11,color(:MUTED))
      end
      def bounds(count=nil)
        width,height=[424,Graphics.width-24].min,[344,Graphics.height-24].min
        height=[height,count*38+122].min if count
        [(Graphics.width-width)/2,(Graphics.height-height)/2,width,height]
      end
      def pointer
        return unless Input.const_defined?(:MOUSELEFT) && Input.respond_to?(:mouse_x) && Input.respond_to?(:mouse_y)
        x,y=Input.mouse_x,Input.mouse_y
        [x,y] if x.is_a?(Numeric) && y.is_a?(Numeric)
      end
      def pointer_down?; Input.const_defined?(:MOUSELEFT) && Input.press?(Input::MOUSELEFT); end
      def pointer_start?; Input.const_defined?(:MOUSELEFT) && Input.trigger?(Input::MOUSELEFT); end

      def choose(title, options, cancel=options.length-1, subtitle=nil)
        raise Error,"Menu online vazio." if options.empty?
        previous_menu=$game_temp.in_menu
        previous_scene=$scene
        @depth=(@depth || 0)+1
        entered=true
        $game_temp.in_menu=true
        ChatPanel.hide
        left,top,width,height=bounds(options.length)
        screen=ChatPanel.create_sprite(width,height)
        screen.x,screen.y=left,top
        screen.z=96000+@depth
        selected=offset=0
        row_height=38
        count=[(height-122)/row_height,1].max
        maximum=[options.length-count,0].max
        closing=[width-49,25,30,28]
        heading,*details=title.to_s.split("\n")
        subtitle ||= details.join(" / ")
        signature=nil
        touch=nil
        loop do
          Graphics.update
          Input.update
          return cancel if $scene!=previous_scene
          point=pointer
          local=point && [point[0]-left,point[1]-top]
          if pointer_start? && local
            touch={origin:local,last:local,offset:offset,dragged:false}
          end
          if touch && local
            delta=local[1]-touch[:origin][1]
            touch[:dragged]=true if delta.abs>8 || (local[0]-touch[:origin][0]).abs>8
            if touch[:dragged]
              offset=[[touch[:offset]-(delta/row_height.to_f).round,0].max,maximum].min
              selected=[[selected,offset].max,offset+count-1].min
            end
            touch[:last]=local
          end
          if touch && !pointer_down?
            if !touch[:dragged] && local && ChatPanel.inside?(local,closing)
              return cancel
            elsif !touch[:dragged] && local && local[0].between?(14,width-15) && local[1]>=84
              index=offset+((local[1]-84)/row_height).floor
              return index if index<options.length && local[1]<84+count*row_height && (local[1]-84)%row_height<34
            end
            touch=nil
          end
          return cancel if Input.trigger?(Input::BACK)
          if Input.trigger?(Input::UP)
            selected=(selected-1)%options.length
          elsif Input.trigger?(Input::DOWN)
            selected=(selected+1)%options.length
          elsif Input.trigger?(Input::USE)
            return selected
          end
          offset=selected if selected<offset
          offset=selected-count+1 if selected>=offset+count
          state=[selected,offset,subtitle]
          if signature!=state
            bitmap=screen.bitmap
            bitmap.clear
            draw_choices(bitmap,heading,subtitle,options,selected,offset,count)
            signature=state
          end
        end
      ensure
        if entered
          ChatPanel.dispose_sprite(screen)
          $game_temp.in_menu=previous_menu if $game_temp
          @depth=[(@depth || 1)-1,0].max
          Input.update
        end
      end

      def nameplate(bitmap, name, state, badge='')
        label,rgb=STATES.fetch(state,STATES["available"])
        bitmap.clear
        bitmap.font.size=16
        decorated=defined?(CosmeticBadges) && CosmeticBadges.show? && CosmeticBadges::IDS.include?(badge)
        name=ChatPanel.fit(bitmap,NordelunaOnline.safe_label(name),decorated ? 232 : 254)
        text_width=bitmap.text_size(name).width
        plate_width=[[text_width+(decorated ? 24 : 8),80].max,260].min
        if decorated
          x=(decorated ? 141 : 131)-text_width/2-17
          c=badge=='community_50' ? Color.new(249,211,117) : Color.new(114,224,231)
          bitmap.fill_rect(x+3,9,3,13,c)
          bitmap.fill_rect(x,13,9,5,c)
          bitmap.fill_rect(x+1,11,7,9,c)
        end
        # Transparent nameplates: a small outline stays readable over every tile.
        bitmap.font.color=Color.new(*NICK_OUTLINE)
        [[-1,0],[1,0],[0,-1],[0,1]].each do |dx,dy|
          bitmap.draw_text((decorated ? 20 : 0)+dx,2+dy,decorated ? 242 : 262,26,name,1)
        end
        bitmap.font.color=Color.new(*NICK_COLOR)
        bitmap.draw_text(decorated ? 20 : 0,2,decorated ? 242 : 262,26,name,1)
        bitmap.font.size=12
        bitmap.font.color=Color.new(12,21,33)
        [[-1,0],[1,0],[0,-1],[0,1]].each { |dx,dy| bitmap.draw_text(dx,21+dy,262,22,label,1) }
        bitmap.font.color=Color.new(*rgb)
        bitmap.draw_text(0,21,262,22,label,1)
        plate_width
      end
    end
  end

  module SocialHub
    class << self
      def open
        return unless $player && $PokemonGlobal
        initial_map=$game_map&.map_id
        loop do
          if NordelunaOnline.pending_trade
            NordelunaOnline.recover_trade
            return if NordelunaOnline.pending_trade
          end
          badge=Friends.badge
          choice=OnlineUI.home_cards
          result=case choice
          when 0 then MapChannel.connect("PRACA") ? :sent : nil
          when 1 then Friends.open
          when 2 then Gifts.open
          when 3 then LunaEconomy.open
          when 4 then nearby
          when 5 then ChatPanel.open_chat
          when 6 then matches
          when 7 then emotes
          when 8 then profile
          when 9 then connection
          when 10 then ContentUpdates.open
          when 12 then LunaEconomy.shop
          else return
          end
          return :sent if result==:sent || initial_map!=$game_map&.map_id
        end
      rescue Error => error
        pbMessage(_INTL("Online: {1}",error.message))
      rescue StandardError => error
        NordelunaOnline.record_online_error(error,"online_hub")
        pbMessage(_INTL("Nao foi possivel abrir esta opcao. O diagnostico foi registrado."))
      end

      def more
        actions=[2,3,4,7,8,10,11]
        n=OnlineUI.choose('Mais do Online',['Presentes','Missoes e comunidade','Jogadores proximos','Emotes','Meu perfil','Atualizacoes','Voltar'],6)
        actions[n]
      end

      def matches
        action=OnlineUI.choose("Batalhas e trocas",["Procurar batalha","Batalha: criar sala","Batalha: entrar por codigo",
          "Troca: criar sala","Troca: entrar por codigo","Recuperar troca pendente","Voltar"],6,
          "Equipes e ofertas sempre passam por confirmacao")
        return Matchmaking.search if action==0
        return NordelunaOnline.recover_trade if action==5
        action-=1
        NordelunaOnline.connect(action<2 ? "battle" : "trade",action.odd?) if action.between?(0,3)
      end

      def profile
        case OnlineUI.choose("Meu perfil",["Alterar nick online","Alterar disponibilidade","Emblemas cosmeticos","Voltar"],3,NordelunaOnline.nickname)
        when 0 then NordelunaOnline.configure_nickname
        when 1
          answer=OnlineUI.choose("Disponibilidade",["Disponivel","Ocupado","Voltar"],2,"Salvo no seu progresso")
          return if answer==2
          previous=$PokemonGlobal.nordeluna_social_status
          begin
            $PokemonGlobal.nordeluna_social_status=%w[available busy][answer]
            Areas.checked_save!
          rescue StandardError
            $PokemonGlobal.nordeluna_social_status=previous
            raise
          end
          Friends.sync if Friends.enabled?
        when 2 then CosmeticBadges.menu
        end
      end

      def connection
        case OnlineUI.choose("Conexao",["Salas privadas","Testar conexao","Diagnostico","Alterar servidor","Sair da praca","Voltar"],5,MapChannel.connection_label)
        when 0 then NordelunaOnline.room_menu
        when 1 then NordelunaOnline.test_connection(true)
        when 2 then ChatPanel.modal_loop(:diagnostic)
        when 3 then NordelunaOnline.configure_server
        when 4
          MapChannel.disconnect
          :sent
        end
      end

      def emotes
        n=OnlineUI.choose("Emotes",["Acenar","Comemorar","Chamar para batalha","Voltar"],3,"Visiveis aos jogadores desta sala")
        if n.between?(0,2)
          MapChannel.send_emote(%w[wave celebrate battle][n])
          :sent
        end
      end

      def nearby
        people=Ghosts.rows.values.sort_by { |v| [(v.data['x']-$game_player.x).abs+(v.data['y']-$game_player.y).abs,v.data['name']] }
        return pbMessage(_INTL("Nenhum treinador nesta area. Entre na praca para encontrar jogadores.")) if people.empty?
        n=OnlineUI.choose("Jogadores proximos",people.map { |v| v.data['name'] }+["Voltar"],people.length,"Toque em um nome para abrir o cartao")
        peer_card(people[n].data) if n>=0 && n<people.length
      end

      def peer_card(peer)
        return if @opening
        @opening=true
        acquired=true
        Friends.activate
        Friends.sync
        known=Friends.instance_variable_get(:@data)
        friend=known['friends'].any? { |row| row['id']==peer['account_id'] }
        state=peer['status'] || 'available'
        choice=OnlineUI.choose(peer['name'],[friend ? "Amizade confirmada" : "Adicionar amigo",
          "Convidar para batalha","Convidar para troca","Voltar"],3,
          "#{OnlineUI::STATES.fetch(state,OnlineUI::STATES['available'])[0]} / Sala #{MapChannel.room_name}")
        if choice==0 && !friend
          Friends.snapshot(Friends.api('social_add','nickname'=>peer['name']))
          pbMessage(_INTL("Pedido enviado a {1}. A amizade depende da confirmacao dele.",peer['name']))
        elsif [1,2].include?(choice)
          Friends.send_invitation({'id'=>peer['account_id'],'nickname'=>peer['name'],
            'status'=>state=='available' ? 'available' : 'busy','compatible'=>true},choice==1 ? 'battle' : 'trade')
        end
      rescue Error => error
        pbMessage(_INTL("Treinador: {1}",error.message))
      ensure
        @opening=false if acquired
      end
    end
  end

  module FriendsActivation
    def activate
      @url=NordelunaOnline.server
      @build=NordelunaOnline.build
      @account=Identity.ensure_registered
      @enabled=true
      @next_poll=0
    end
  end
  Friends.singleton_class.prepend(FriendsActivation)

  module HubChannel
    def accept_join(reply)
      result=super
      Friends.activate if reply['revision'].to_i>=6
      result
    end

    # Keep the avatar/status alive while the battle owns foreground requests.
    # Only use an idle transport; never start a second request alongside it.
    def keepalive
      return super unless @suspended
      acquired=false
      return unless managed? && active? && @desired && Areas.active?
      return if @worker || @updating || @keeping_alive || foreground_request || !Transport.idle?
      return if NordelunaOnline.now<(@next_keepalive || 0)
      @keeping_alive=acquired=true
      @next_keepalive=NordelunaOnline.now+3
      start_room_request({'action'=>'map_ping','token'=>@token,'after'=>@chat_cursor || 0,'chat_epoch'=>@chat_epoch},:ping)
    rescue StandardError => error
      connection_failed(error)
    ensure
      @keeping_alive=false if acquired
    end

    def connection_failed(error)
      if @suspended
        # A failed presence heartbeat must not transfer maps during a battle.
        RoomChannel.instance_method(:connection_failed).bind(self).call(error)
      else
        super
      end
    end
  end
  MapChannel.singleton_class.prepend(HubChannel)

  module HubEntry
    def open; SocialHub.open; end
  end
  singleton_class.prepend(HubEntry)
end

%i[nordeluna_map_emotes nordeluna_friends nordeluna_room_chat nordeluna_diagnostics nordeluna_nearby_players].each do |key|
  MenuHandlers.remove(:pause_menu,key) if MenuHandlers.respond_to?(:remove)
end
MenuHandlers.add(:pause_menu,:nordeluna_online,{
  'name'=>proc { n=NordelunaOnline::Friends.badge; n+=1 if defined?(NordelunaOnline::Gifts) && NordelunaOnline::Gifts.pending; n>0 ? _INTL('Online ({1})',n) : _INTL('Online') },
  'order'=>45,'condition'=>proc { $game_temp && !$game_temp.in_battle },
  'effect'=>proc { |menu| next NordelunaOnline.run_pause_action(menu) { NordelunaOnline.open } }
})
