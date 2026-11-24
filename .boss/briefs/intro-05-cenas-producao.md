Goal: Configurar as 6 cenas finais + título da abertura no builder existente, preparar legendas da narração e scripts de render/montagem. NÃO renderize a abertura inteira (o chefe roda os renders longos); renderize só quadros de checagem.

Leia antes: Cinematics/Intro/blender/intro_builder.py, scene01.py, title.py, test_builder.py, Cinematics/Intro/BRIEFING.md (Parte B.4 = roteiro). Blender: "D:\Steam\steamapps\common\Blender\blender.exe" -b. FFmpeg NÃO acessível no seu sandbox (não rode; só escreva o script). Nenhum comando git que altere estado.

Files (só estes):
- Cinematics/Intro/blender/scene01.py (ajustar tempos) ; scene02.py ... scene06.py (novos) ; title.py (melhorar a mancha) ; intro_builder.py (só se precisar de algo pequeno)
- Cinematics/Intro/blender/render_all.py (novo; Python normal, não Blender: chama o Blender headless para cada cena em sequência; argumentos opcionais --only scene03 e --preview; saída renders/<scene>/frames/####.png)
- Cinematics/Intro/assemble.py (novo; Python normal + ffmpeg do PATH: concatena todas as sequências PNG na ordem scene01..scene06,title a 30 fps -> renders/final/BrassSouls_Intro_textless.mp4; depois queima a legenda .ass -> renders/final/BrassSouls_Intro.mp4. H.264, yuv420p, CRF 18, +faststart, sem áudio. Use o filtro subtitles com fontsdir apontando para Assets/Art/UI/BrassSouls/Fonts (Cinzel-Regular.ttf). Cuidado com escape de caminho Windows no filtro: rode a partir de Cinematics/Intro com caminhos relativos.)
- Cinematics/Intro/narration/intro.srt e intro.ass (novos) ; Cinematics/Intro/narration/ROTEIRO_NARRACAO.md (texto, tempos, instruções p/ gravar voz depois)
- Quadros de checagem em Cinematics/Intro/renders/checks/

Regras gerais de todas as cenas:
- Cada cena começa no papel puro e termina no papel puro (out_start/out_end), mesmo "paper_image" (scene01/L0_paper.png) e grão fixo na tela, como já implementado. Use os mesmos defaults de tinta/aquarela da cena 1.
- Movimentos suaves; nada brusco. Imagens têm proporções variadas: respeite a proporção real.
- Para cada cena, renderize quadros de checagem a 100% (use --frames N-N) e OLHE: (a) meio da fase de tinta, (b) pintura completa, (c) 0.3 s antes do out_start. Corrija enquadramento (sem borda vazia aparecendo, sem corte feio de personagem) e tempos se necessário. Salve como renders/checks/sceneNN_a.png etc.

Linha do tempo final (duração por cena; total 61 s):
scene01 9 s | scene02 9 s | scene03 10 s | scene04 9 s | scene05 10 s | scene06 8 s | title 6 s

scene01 (cidade, já existe): duração 9 s; mantenha a revelação atual; out 8.0–9.0.

scene02 (cidade viva) — illustrations/scene02: L1_bg cover (tem linhas: ink 0.2–2.8, color 1.8–4.6, direção diagonal da esquerda-baixo); "ether" pulse como na cidade da cena 1 (lampiões). L2_airship: pos inicial (0.22, 0.20), width 0.30, move (+0.30, -0.02) ao longo da cena, bob (0.006 da altura, 3 s), ink 1.4–3.2, color 2.8–4.8. Câmera push 5%, pan 2%. out 8.0–9.0.

scene03 (o preço) — illustrations/scene03: L1_bg mostra a cidade em cima e a caverna com a fenda de Éter Negro embaixo. Faça a câmera DESCER da cidade até a fenda: enquadramento inicial na metade de cima, final na metade de baixo (overscan/pan_y o quanto precisar, sem mostrar borda). ink 0.2–3.0, color 1.5–4.5; ether pulse (veios azuis). L2_souls: sem tinta (ink None), cor 3.6–5.6 (surgem brilhando), pos centro, width ~0.85, move (0, -0.10) descendo rumo à fenda, glow_pulse (2.0 s, 0.3), leve bob. L3_pipes: fit bottom, width 1.06, ink 4.2–5.6, color 5.2–6.8, parallax 1.4. out 9.0–10.0.

scene04 (o Mestre) — illustrations/scene04: o Mestre surge PRIMEIRO por tinta se espalhando do centro: L2_master direction "radial" center (0.5, 0.5), ink 0.2–2.2, color 1.6–3.8, pos (0.5, 0.50), width tal que ele ocupe ~80% da altura do quadro; ether pulse forte nos azuis (olhos, núcleo, corrente), bob de respiração (0.004, 4 s). L1_bg depois, também radial do centro: ink 1.0–3.2, color 2.4–4.8, ether pulse leve (lanternas). Câmera push-in 8% lento rumo ao Mestre. out 8.0–9.0.

scene05 (Pedraluz) — illustrations/scene05: L1_bg cover ink 0.2–2.8, color 1.5–4.2; ether pulse (fila de lanternas azuis na montanha). L2_village: fit bottom, base ~4% abaixo da borda inferior, width ~0.60, centralizada um pouco à esquerda se a composição pedir (veja o rio/estrada), ink 2.2–4.2, color 3.6–5.6, ether pulse leve. L3_foreground: fit bottom, width 1.08, ink 4.4–5.6, color 5.2–6.6, sway 0.4°. Câmera pan 3% para a direita (rumo às lanternas). out 9.0–10.0.

scene06 (o sobrevivente) — illustrations/scene06: L1_bg cover ink 0.2–2.4, color 1.4–3.8. L2_hero: fit bottom, herói centralizado, figura com ~55% da altura do quadro, pés ~8% acima da borda inferior (a estrada deve seguir atrás dele rumo ao norte), ink 1.6–3.4, color 2.8–4.6, ether pulse (condutos e espada). L3_foreground: fit bottom, width 1.08, ink 3.6–4.6, color 4.2–5.4, sway leve. Câmera push-in 6%. out 7.0–8.0.

title.py: a mancha azul hoje parece um oval desfocado. Torne-a aquarela: silhueta irregular (distorção por ruído forte, lobos), borda com acúmulo de pigmento mais escuro e fino (wet edge ~1–2% da largura), interior com variação de valor e granulação (#1E3A5F a #2B5C8A, nunca preto), borda externa com franjas/ramificações suaves. Mantém o resto (logo, animação, fade para preto 4.6–6.0).

Legendas (narração em texto; o jogo é em português). Tempos absolutos no vídeo final:
1. 1.0–8.0 "Dizem que o Éter mudou para sempre o destino deste mundo."
2. 10.0–17.2 "Com ele, cidades floresceram, máquinas ganharam vida, e o impossível deixou de ser sonho."
3. 19.2–27.2 "Mas o Éter Negro cobrava um preço que ninguém ousava dizer em voz alta: ele devorava almas."
4. 29.0–36.2 "E alguém aprendeu a dominá-lo... e a colher almas com mãos de goblins."
5. 38.2–46.2 "Longe das grandes cidades, a pequena Pedraluz dormia sem saber o que descia das montanhas."
6. 48.0–54.4 "Quando o dia nasceu, restava alguém para ir atrás do que foi levado."
.ass: PlayResX 1920 / PlayResY 1080, fonte "Cinzel", tamanho ~46, texto cor de tinta #1F2B36 com contorno/halo cor de papel #F3EAD3 (Outline ~3, Blur ~3, sem caixa), centralizado embaixo com margem ~70 px, no máximo 2 linhas (quebre manualmente em ponto natural), fade in/out 400 ms (\fad). Atenção: cores ASS são &HBBGGRR.
.srt com os mesmos textos/tempos.

Done when (cole a saída/descrição):
1) Quadros de checagem a/b/c de scene02..scene06 + title (2 quadros) salvos em renders/checks/ e descritos em uma linha cada.
2) python Cinematics/Intro/blender/render_all.py --help funciona; python -c "import ast;ast.parse(open('Cinematics/Intro/assemble.py',encoding='utf-8').read())" ok.
3) Lista final de arquivos criados/alterados.
