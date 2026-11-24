ADENDO (vale sobre o brief abaixo):
- Branch: pode trabalhar na branch atual. Os arquivos ficam em Cinematics/ (fora de Assets) e não tocam nas alterações existentes. NÃO rode nenhum comando git que altere estado (nada de checkout, add, commit, stash). As alterações preexistentes não são suas: ignore-as.
- FFmpeg NÃO está acessível no seu sandbox: NÃO gere o MP4 e não use ffmpeg/ffprobe. Entregue só os quadros PNG em Cinematics/Intro/renders/prototype_scene01/frames/0001.png..0240.png (100%, 1920x1080). O chefe faz a codificação.
- "Done when" passa a ser: os 240 PNGs existem em 1920x1080 (confirme com o Python do Blender ou com Pillow), e você olhou os quadros 15, 60, 120 e 225 (copie-os como check_0015.png etc. em renders/prototype_scene01/) e descreveu o que vê em cada um.

==== BRIEF ORIGINAL ====
Goal: Script Python do Blender que monta uma cena 2D em camadas (ilustração de livro de lendas ganhando vida) e renderiza um protótipo de 8 s da cena 1 em MP4.

Blender: "D:\Steam\steamapps\common\Blender\blender.exe" (5.3, rode headless com -b --python). FFmpeg está no PATH. Não instale nada.

Files (só estes):
- Cinematics/Intro/blender/intro_builder.py   (biblioteca: build_scene(config) + render; reutilizável para as próximas 5 cenas)
- Cinematics/Intro/blender/scene01.py          (config da cena 1; chama o builder; uso: blender -b --python scene01.py -- [--preview] [--frames A-B])
- Cinematics/Intro/blender/scene01.blend       (salvo pelo script)
- Cinematics/Intro/renders/prototype_scene01/frames/####.png  (gerados)
- Cinematics/Intro/renders/prototype_scene01.mp4              (gerado)
Imagens de entrada (NÃO alterar): Cinematics/Intro/illustrations/scene01/{L0_paper,L1_sky,L2_city,L3_foreground}.png (tamanhos diferentes entre si; L2 e L3 têm alpha).

Saída: 1920x1080, 30 fps, 240 quadros, MP4 H.264 yuv420p, CRF 18 (ffmpeg -framerate 30 -i frames/%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart).

Cena (tudo por script, caminhos relativos ao .py via __file__):
- Câmera ORTOGRÁFICA olhando -Z. Cada camada = plano com a imagem na proporção real, material só de Emission (strength 1) misturado com Transparent pelo alpha. Nada de luz.
- Color management: view transform "Standard", look None, exposure 0, gamma 1 (as cores do PNG têm de sair iguais). Imagens com colorspace sRGB.
- Render: EEVEE (se transparência por mistura der problema, use Cycles GPU com 16 amostras; diga qual usou). Fundo do mundo preto, mas o papel cobre tudo.
- Encaixe: L0 papel e L1 céu cobrem o quadro inteiro o tempo todo (com folga p/ o movimento). L2 cidade centralizada, base encostada ~3% abaixo da borda inferior, largura ~92% do quadro. L3 primeiro plano cobre a largura do quadro, base alinhada à borda inferior.
- Alpha: L3 tem halo esbranquiçado semitransparente -> alpha final = smoothstep(0.55, 0.85, A). L2 -> smoothstep(0.15, 0.6, A). Parametrizável por camada no config.

Efeito "tinta e aquarela surgindo" (no shader de cada camada, parametrizável por camada no config com tempos em segundos):
- ink = máscara das linhas de tinta da própria ilustração: 1 - smoothstep(0.16, 0.40, luminância), multiplicado pelo alpha. Cor da tinta: #1F2B36.
- Máscara de revelação m = mistura de um gradiente direcional (direção configurável, ex.: de baixo-esquerda para cima-direita) 60% + Noise Texture (scale ~3.5, detail 8, roughness 0.6) 40%, normalizada 0..1.
- Linhas: visíveis onde m < p_ink(t) com borda suave 0.03. p_ink anima 0->1.08 entre ink_start e ink_end (ease in-out).
- Cor: visível onde m2 < p_col(t) com borda suave 0.10, m2 = outro noise (scale ~2.2, detail 6) 50% + mesmo gradiente 50%. Na faixa da borda da cor, escureça/sature levemente (borda molhada de aquarela, ~12%).
- Saída da camada: cor = mix(tinta, cor_da_imagem, colorMask); alpha = A_final * max(lineMask*ink, colorMask).
- Camadas sem linhas (papel, céu) usam ink_start=None: só a cor floresce com o noise (efeito wet-in-wet).
- Textura de papel por cima de tudo: no compositor, multiplique a imagem final pelo L0_paper normalizado (brilho médio -> 1.0) com fator 0.25, para os grãos aparecerem em toda a pintura.

Linha do tempo da cena 1 (s): papel visível de 0 a 8. Céu cor 0.4–3.2. Cidade tinta 0.3–3.2, cor 2.4–5.2. Primeiro plano tinta 3.2–5.0, cor 4.4–6.2. De 6.2 a 8 a pintura completa segue viva.

Movimento (suave, sem exagero, ease in-out):
- Câmera: ortho scale cai 6% ao longo dos 8 s (push-in lento) com leve pan horizontal de 2% da largura.
- Parallax: cada camada desloca em X com fator relativo ao pan (céu 0.3, cidade 0.6, primeiro plano 1.4) e o primeiro plano escala +3% extra.
- Ambiente: céu desliza devagar em X (nuvens), primeiro plano balança ±0.4° em torno da base (ciclo ~5 s). Brilho de éter: pixels azuis saturados da cidade (hue ~0.55–0.62, sat > 0.5, valor > 0.6) pulsam 1.0–1.25 de intensidade num ciclo de ~2.5 s.

Rules: Python do Blender apenas (bpy, numpy embutido). Sem addons externos. Nada fora dos Files. Código legível, config da cena em dict no topo de scene01.py. Use --preview para render rápido a 50% (para você testar), mas a entrega final é 100%.

Done when (rode e cole a saída):
1) ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,pix_fmt -of default=nw=1 Cinematics/Intro/renders/prototype_scene01.mp4  -> h264, 1920, 1080, 30/1, 240, yuv420p
2) Extraia quadros 0.5 s, 2 s, 4 s, 7.5 s para Cinematics/Intro/renders/prototype_scene01/check_*.png e confirme olhando: 0.5 s = papel quase vazio com início de traços; 2 s = linhas da cidade e céu florescendo; 4 s = cidade ganhando cor; 7.5 s = pintura completa, cores fiéis (sem lavado/escurecido), sem halo branco no primeiro plano.
