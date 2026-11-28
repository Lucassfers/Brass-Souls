Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: corrigir o visual do motor de pincel; o demo atual lê como "camuflagem" (pílulas curtas e gordas, contraste alto).

Files: ArtSource/Pincel/pincel.py e .boss/pincel/demo.png (só esses).

Mudanças:
1. Forma da pincelada = pincel chato real, ASSIMÉTRICA:
   - início: ponta reta/levemente chanfrada (pincel carregado encostando), sem afinar em elipse;
   - corpo: largura constante, bordas laterais com 1 px de irregularidade ocasional;
   - últimos 20-35% do comprimento: o corpo se desfaz em fios (pincel secando). Cada fio termina num ponto aleatório
     desse trecho; ~30% dos fios passam até 25% além do fim. Nada de ponta oval/cápsula.
2. Fios por cima do corpo (a "cerda" do vídeo): ~40% dos fios com cor UM degrau inteiro da family acima ou abaixo da
   cor da pincelada (não meio degrau), o resto com a cor da pincelada; começam e param ao acaso ao longo do corpo.
   Para isso a pincelada precisa saber a paleta: aceite rgb OU índice; mude Stroke para
   (x_m, y_m, angle_deg, length_m, width_m, color) em que color é rgb ou int (índice na palette passada a
   Canvas(..., palette=...)). Com rgb sem paleta, use a cor ±value_step em HSV.
3. Contraste: family padrão value_step 0.03; scatter sorteia d com pesos {0: 0.4, -1: 0.25, +1: 0.25, -2: 0.05, +2: 0.05}.
4. SS padrão = 1 (constante SS = 1 no topo do módulo): visual pixelado, só cores da paleta.
5. Demo (a): length (0.3, 0.8), width (0.05, 0.11), coverage 2.4, angle 38, jitter 4; renderize ss=1 apenas, mas
   acrescente ao lado o MESMO tile reduzido para 50% com NEAREST (simula o tile visto a ~8 m no jogo).
   (c): pincelada grande largura 0.3 m, comprimento 1.2 m, ampliada 3x, sobre a base, mostrando início reto e fim em fios.
6. Selftest continua passando (ajuste os asserts que dependem do formato do Stroke). Acrescente: com palette e ss=1,
   o número de cores distintas da imagem <= len(palette) (só cores da paleta).

Done when: `python ArtSource/Pincel/pincel.py --selftest` passa e `--demo .boss/pincel/demo.png` gera o PNG; imprima o
desvio de Y' do tile (alvo 6-11).
