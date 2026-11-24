# História e cenário da demo — "A Colheita de Pedraluz"

Cena: `Assets/Scenes/Scene_World_02.unity` (mapa novo). Branch: `feat/visual-do-mundo` (decisão do usuário, sem commit).
Decisões do usuário (17/11/2026): inimigos = vizinhos desalmados pelo Éter Negro; o orc é o guardião das almas;
história contada por textos + NPC da Ordem; renascimento/checkpoint FORA deste trabalho.

Percurso: vila (início, em 0,0,0) -> desfiladeiro (batedor da Ordem) -> acampamento e mina -> névoa -> arena do orc.

1. [x] demo-01-scripts (+ 01b: abertura começa em preto; compilado pelo Claude via MCP, sem erros) — `StoryUI`, `StoryNote`, `StoryTrigger`, `StoryDirector` em `Assets/Scripts/Story/`. Sem Editor.
2. [x] demo-02-cena (astra montou; 02b/sol corrigiu batedor, frascos e almas; capturas revisadas) — monta cenário, pontos de história, NPC, diretor e textos na cena; renomeia boss e inimigo comum;
       capturas para revisão. Precisa de 01 compilado e da ponte Unity MCP conectada.
3. [x] demo-03-teste (+ 01c legenda acima dos quick slots corrigida, 03b reteste ok) — jogar do menu: cartão de abertura, um "Examinar", fala do NPC, final forçado; capturas. Precisa de 02.

# Árvores e chão anime (17/11, 02:00) — protótipo pronto, NADA aplicado no mapa

Arquivos novos: `Shaders/AnimeFoliage.shader`, `Trees/Editor/AnimeTreeBuilder.cs` + prefabs em `Assets/Art/Environment/Trees/`,
`Textures/generate_anime_textures.py` + PNGs, layers `Grass Anime`/`Dirt Anime`. Capturas `UIReview/Visual/anime_*`.
Revisão do Claude: direção certa (copas fofas, sombra suave, chão limpo). Ajustar antes de aplicar:
- copas grandes demais na escala das instâncias atuais (tapam a vila na vista do alto) -> escala ~0,6-0,7;
- estrada ficou cinza/apagada -> terra dourada mais quente (design.md: "caminhos de terra dourada"); um pouco mais de saturação no chão;
- cena geral ficou lavada/enevoada na vista do alto -> conferir contraste;
- billboards distantes e aviso de Soft Occlusion do Terrain: validar.
Aplicar (só com aprovação do usuário): trocar protótipos no TerrainData (Tree1/2 -> Redonda A/B, Tree3 -> Pinheiro Anime) e as camadas Grass/Dirt pelas Anime.

# Histórico

Refazer sono + despertar do Orc Boss — concluído (briefs 01-sono, 02-despertar, 03-exportar, 03a-exportar-sono).

## Caldeira da Ordem (checkpoint) — 20/11/2026
1. [x] caldeira-01-blender: gerador Blender + FBX + renders (Claude revisa renders)
2. [x] caldeira-02-detalhe: v2 com detalhes, atlas pintado, peças móveis, prévias on/off
3. [x] caldeira-03-unity: import, materiais URP Lit, script visual on/off (ponteiro tremendo, vapor, luz), prefab (precisa de 02)

## Caldeira — animação de ativação (opção A: girar a válvula) — 20/11/2026
Contrato de tempo (t = 0 no Interact) usado pelos dois briefs:
válvula 0° até 0,55 s; 0,55–1,00 smoothstep 0→120°; 1,00–1,15 parada (troca de pegada); 1,15–1,60 smoothstep 120→240°; depois 240°.
1,60 caldeira "pega" (Éter acende com flicker até 2,4; ponteiro 30→270° com overshoot até 2,6); 2,00 rajada de vapor; 2,60 apito; ~2,8 loop ligado. Clipe do jogador 3,3 s.
4. [x] caldeira-04-anim (astra): CaldeiraActivateBuilder (mocap/IK, fora de Assets) -> Activate_Caldeira_Da_Ordem_01.anim + estado no Humanoid.controller + ponto de ativação medido + prévias
5. [x] caldeira-05-scripts (sol, precisa de 04): CaldeiraVisual na linha do tempo nova + CaldeiraDaOrdemInteractable compilando, encaixe do jogador e ligação ao visual
6. [~] caldeira-06-blender (astra; .blend OK; validação da volta pendente: torção de perna 0,045 > 0,01, Codex parou no limite): ida Unity->Blender (.blend editável com personagem Synty + caldeira) e volta Blender->FBX humanoid validada; controller continua no .anim até o usuário terminar os ajustes
7. [x] caldeira-07-rig (feito pelo Claude: Codex no limite até 4:48, usuário insistiu): build_caldeira_rig.py — controles FK/IK com polo, IK_FK por membro, torção por Locked Track, chaves reduzidas (1460); export só deform; ida e volta = 9 mm máx

## Vapor volumétrico da chaminé — 21/11/2026
Base: post "Stylized Rolling Clouds" (MinionsArt), adaptado para pluma subindo; referência em ArtSource/VFX/RollingClouds/.
1. [x] vapor-01-volume (astra): shader raymarch VaporVolumetrico + luz anime 2 tons + _Fill/_Burst/_Fade no CaldeiraVisual + material + filho no prefab
2. [x] vapor-02-visual (sol): luz em 3 tons, crevice, amostra de sombra em metros, early-out
3. [x] vapor-03-valores (luna): calibração (densidade 60, crevice 0.25, tons 0.15/0.45)
4. [x] vapor-04-perto-e-chapeu (astra): passos adaptativos, fade perto da câmera, sombras baratas, anel+recorte do chapéu (16,6 -> ~5 ms perto, 1080p)
5. [x] vapor-05-zona-chapeu (terra): fumaça rala/roída na altura do chapéu + calibração
6. [x] vapor-06-baforadas (astra): puffs de partícula com shader VaporPuff (lóbulos, 3 tons, dissolve), ritmo de maria fumaça no CaldeiraVisual, volume encurtado para 0,9 m
7. [x] vapor-07-ajustes-baforada (sol): base sombreada, borda na contraluz, calibração (perto: ~1-2 ms total)
8. [x] vapor-08-remover-puffs (terra): puffs de partícula removidos a pedido do usuário; volume da boca e pulso mantidos
9. [x] caldeira-09-fumaca-hitbox (terra): fumaça constante (sem pulso) + BoxCollider único 1,05x1,46x1,04, cápsula removida
10. [x] vapor-10-bracos (terra): fade em curva, erosão por altura (braços), balanço lateral, caixa 1,5 m (perto ~3,5-5 ms 1080p)

# Cinemática de introdução (22/11/2026) — briefing em `Cinematics/Intro/BRIEFING.md`

Pipeline: ilustrações em camadas pelo image_generation do Codex -> Blender 5.3 (D:\Steam\steamapps\common\Blender\blender.exe, -b) com planos de imagem,
câmera ortográfica, revelação tinta->aquarela por máscara de ruído, parallax -> MP4 por FFmpeg -> VideoPlayer na Unity.
1. [x] intro-01-ilustracao-cena1 (terra) — camadas da cena 1 em `Cinematics/Intro/illustrations/scene01/`.
2. [x] intro-02-blender-prototipo (sol) — script Blender + render 8 s `Cinematics/Intro/renders/prototype_scene01.mp4`. Precisa de 01.
3. [x] protótipo validado pelo Claude (Blender > Whiteboard)
4. [x] intro-03..07 (vídeo final pronto; Unity compila; falta ver tocar no Editor com foco) cenas 2-6 (ilustrações) / intro-04 montagem final / intro-05 Unity VideoPlayer (branch feat/cinematica-de-introducao).
