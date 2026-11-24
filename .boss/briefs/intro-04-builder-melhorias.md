Goal: Evoluir o builder Blender da abertura para suportar as 6 cenas + título, corrigindo 2 problemas vistos no protótipo.

Contexto: Cinematics/Intro/blender/intro_builder.py (biblioteca, config-driven) e scene01.py (config da cena 1) já funcionam: renderizam PNGs 1920x1080/30 fps com EEVEE. Leia os dois antes. Mantenha a arquitetura (config dict por cena -> build_scene -> render). FFmpeg NÃO está acessível no seu sandbox: só PNGs. Blender: "D:\Steam\steamapps\common\Blender\blender.exe" -b. Nenhum comando git que altere estado.

Files (só estes):
- Cinematics/Intro/blender/intro_builder.py (alterar)
- Cinematics/Intro/blender/scene01.py (alterar só o necessário)
- Cinematics/Intro/blender/title.py (novo: cena do título)
- Cinematics/Intro/blender/test_builder.py (novo: autoteste rápido sem Blender? se impossível, um teste com --preview de poucos quadros)
- Saídas em Cinematics/Intro/renders/** (PNGs gerados)

Correções:
1. Papel sob a tinta: hoje, na fase de tinta, a camada é transparente fora das linhas e o céu aparece através da cidade (cidade fica azulada). Novo comportamento por camada (opção "paper_fill": True, padrão True para camadas com ink_start): onde a máscara de linha já passou (lineMask) e dentro do alpha da camada, preencher com a cor do papel (amostrar a textura L0 do config "paper_image" em coordenadas de tela, ou cor média do papel) sob as linhas; quando a cor chega (colorMask), troca pela cor da ilustração. Resultado: o desenho aparece em tinta sobre papel, cobrindo o que está atrás.
2. Borda molhada do céu: em camadas sem tinta (ink_start None), a borda da cor está criando manchas acinzentadas. Troque o escurecimento por leve aumento de saturação (sem escurecer) e deixe a intensidade configurável ("wet_edge": 0.04 padrão nessas camadas, 0.12 nas com tinta).

Novos recursos (todos por config de camada/cena):
3. "direction": além do vetor atual, aceitar "radial" com "center": (x,y) em 0..1 do quadro -> revelação de dentro para fora (mancha de tinta se espalhando).
4. Saída para o papel: config de cena "out_start"/"out_end" (s). Nesse intervalo todas as camadas fazem a revelação ao contrário (cor some primeiro, depois as linhas), voltando ao papel puro no out_end, usando o mesmo tipo de máscara com ruído. A cena começa no papel puro (já é assim) e termina no papel puro: assim cenas consecutivas emendam por corte seco sem salto.
   IMPORTANTE: o papel (L0) e o grão do compositor têm de ficar FIXOS em relação à tela (não acompanham push-in/pan/parallax), para o papel puro ser idêntico entre cenas. Use o mesmo L0 (Cinematics/Intro/illustrations/scene01/L0_paper.png) em todas as cenas via config "paper_image".
5. Animação de elementos (por camada, opcionais):
   - "rotate": graus por segundo em torno do centro da camada (engrenagem girando).
   - "move": (dx, dy) em frações da largura do quadro ao longo da cena (dirigível atravessando, almas descendo), com ease linear.
   - "bob": (amplitude em fração da altura, período s) -> flutuação senoidal vertical.
   - "pos": (x, y) centro da camada em 0..1 do quadro e "width" em fração da largura (além dos fits existentes "cover" e "bottom").
   - "glow_pulse": (período, amplitude) pulsando a intensidade da camada inteira (almas).
   - Manter "ether", "sway", "drift", "parallax", "extra_scale" existentes.
6. Câmera por cena: "push_in" e "pan" já existem; aceitar também "pan_y" (fração da altura; positivo = câmera desce).
7. Resolução de imagens: as camadas têm tamanhos variados (ex.: 1536x1024, 1672x941, 1752x897). O encaixe deve respeitar a proporção real de cada PNG.

title.py (cena do título, 6 s, 180 quadros, saída Cinematics/Intro/renders/title/frames/####.png):
- Fundo: papel L0 fixo (igual às cenas) + grão.
- 0.0–1.6 s: uma mancha de aquarela azul profunda (#1E3A5F para #2B5C8A, bordas irregulares por ruído, levemente mais escura nas bordas como aquarela) floresce do centro (revelação radial), ocupando ~70% x 60% do quadro, bordas suaves orgânicas; o resto continua papel.
- 1.0–2.6 s: logo entra por revelação radial com ruído (sem tinta): camadas de Assets/Art/UI/BrassSouls/Logo/ (somente LEITURA): logo-back.png, logo-gear.png, logo-hand-hour.png, logo-hand-minute.png, logo-hand-second.png, logo-front.png. Posições/tamanhos pelo logo-layout.json da mesma pasta (canvas lógico 900x520, centerX/centerY = centro do relógio; gearSize/hourSize/minuteSize/secondSize = tamanhos em unidades do canvas lógico; back e front ocupam o canvas inteiro). Ordem de cima para baixo: front, second, minute, hour, gear, back. Logo com largura ~58% do quadro, centralizado. Confira visualmente se as peças se alinham com Assets/Art/UI/BrassSouls/Logo/brass-souls-logo.png (a composição pronta); se o alinhamento pelo json não bater, use brass-souls-logo.png como camada única e só anime a engrenagem por cima se encaixar perfeitamente; caso contrário, sem animação de peças.
- Animação: engrenagem gira 8°/s; ponteiro dos segundos avança 6° por segundo em passos (tique); minuto e hora quase parados. Brilho de éter (pixels azuis) pulsa leve.
- 4.6–6.0 s: tudo some para PRETO (fade de 1.4 s), para a passagem ao jogo.
- Cores fiéis (Standard view transform, como nas cenas).

Done when (rode e cole a saída):
1) Re-render da cena 1 com as correções e saída ao papel (out_start 7.0, out_end 8.0 só para teste; a config final virá depois) em Cinematics/Intro/renders/prototype_scene01/frames (240 PNGs). Copie e descreva check_0090.png (cidade em tinta: deve aparecer sobre papel, sem céu atrás das linhas) e check_0238.png (papel quase puro).
2) title.py renderizado: 180 PNGs em renders/title/frames; copie e descreva renders/title/check_0060.png e check_0120.png (logo legível sobre a mancha azul, peças alinhadas).
3) Diga quais recursos (rotate, move, bob, pos, glow_pulse, radial, pan_y) você testou e como (pode ser com --preview e poucos quadros numa config de teste dentro de test_builder.py).
