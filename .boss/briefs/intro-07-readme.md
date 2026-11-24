Goal: Escrever o README da abertura e um .gitignore local para os quadros intermediários.

Files (só estes): Cinematics/Intro/README.md (novo), Cinematics/Intro/.gitignore (novo). Leia antes: Cinematics/Intro/BRIEFING.md, blender/render_all.py, assemble.py, narration/ROTEIRO_NARRACAO.md, Assets/Scripts/Cinematics/IntroCinematicPlayer.cs. Nenhum comando git que altere estado. Não rode render nem ffmpeg.

.gitignore (relativo à pasta Cinematics/Intro/): ignorar renders/**/frames/, renders/preview/, renders/test_builder/, blender/__pycache__/, *.blend1. NÃO ignorar renders/final/, renders/checks/, renders/prototype_scene01.mp4, illustrations/, blender/*.py, blender/*.blend.

README.md em português, curto e prático (até ~120 linhas), seções:
1. O que é: abertura ilustrada de ~61 s (livro de lendas em tinta e aquarela), 6 cenas + título, 1920x1080, 30 fps, H.264 sem áudio; narração como legenda queimada em Cinzel. Roteiro e decisões de lore: BRIEFING.md.
2. Estrutura de pastas (illustrations/sceneNN com L0..L3 e prompts.md; blender/ com intro_builder.py, sceneNN.py, title.py, render_all.py, test_builder.py; narration/; renders/final/BrassSouls_Intro.mp4 e _textless.mp4; renders/checks/).
3. Requisitos: Blender 5.3 em "D:\Steam\steamapps\common\Blender\blender.exe" (não está no PATH; render_all.py aceita --blender), Python 3 com Pillow, FFmpeg no PATH com libass.
4. Como renderizar: comandos de render_all.py (tudo, --only, --preview, --frames, --checks), depois `python assemble.py` dentro de Cinematics/Intro (veja os argumentos reais do assemble.py). Tempo de render: deixe "<preencher>".
5. Como trocar uma ilustração ou mexer em tempos (config dict de cada sceneNN.py; chaves principais: ink_start/ink_end, color_start/color_end, out_start/out_end, direction/radial, move, bob, rotate, glow_pulse, ether, parallax, pos/width/fit). Regra: cada cena começa e termina no papel puro.
6. Narração: legendas em narration/intro.ass/.srt; para gravar voz, ver ROTEIRO_NARRACAO.md; música/voz só com licença para distribuição.
7. Unity: o vídeo final é copiado para Assets/StreamingAssets/Cinematics/BrassSouls_Intro.mp4; IntroCinematicPlayer toca em Novo Jogo (não em Carregar), pula com qualquer tecla/botão após 0,75 s, sem arquivo -> segue direto; como testar no Editor (Play na Scene_Main_Menu_01, Novo Jogo com slot livre).
8. Whiteboard Video Engine: testado e descartado (parecia quadro branco; ~11 min por 8 s); instalado isolado em D:\Tools\whiteboard-video-engine.

Done when: os 2 arquivos existem; README sem afirmações que não estejam nos arquivos lidos.
