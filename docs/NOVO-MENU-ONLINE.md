# Menu Online com artes próprias

O menu principal usa quatro cartões: Praça, Batalhas, Amigos e Loja. Chat,
Conexão, Mais e Voltar ficam na faixa inferior. Setas, confirmação, cancelamento
e toque continuam disponíveis; arrastar o dedo não aciona uma opção.

As oito imagens originais são preservadas, sem alterações, em
`game-plugins/Nordeluna Online/assets/home-*.png` e `assets/luna-coin.png`. O arquivo
`home-artwork.json` define o recorte transparente dos ícones e da moeda. A escala é aplicada
pelo jogo, preservando a proporção. O botão azul é o estado normal e o dourado
indica a seleção. O mesmo fundo claro é usado no menu principal, nas listas,
no chat, no diagnóstico, na busca de batalha e na prévia da loja. Textos sobre
o fundo claro usam azul escuro; textos sobre botões azuis usam branco ou dourado.
Os textos dos cartões e botões inferiores têm margem superior maior para
compensar a posição da fonte no RGSS.

Para importar novamente os arquivos enviados pelo autor, execute
`python scripts/import-online-menu-art.py --source "PASTA DAS ARTES"`. Para conferir o layout sem abrir um
save, execute `python scripts/preview-online-home.py`. As prévias são geradas em
`build/online-menu-preview`; são renderizações do layout Ruby, não capturas de
um aparelho Android.

O instalador local `python scripts/install-online-menu-art.py` exige o jogo e o
editor fechados, faz backup das fontes substituídas e do pacote compilado, e
confere se as imagens foram incluídas no patch Windows. A instalação local não
publica no GitHub, no Discloud nem gera um novo APK.
