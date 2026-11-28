# Reações de bloqueio (26/11/2026) — branch feat/reacoes-de-bloqueio (nasceu da dev 06d8ea93)

Pedido: Block_Ping_01, Block_Light_01, Block_Medium_01, Block_Heavy_01, Block_Colossal_01, "o mais Elden Ring possível".
Decisão: corpo/pernas/raiz = reações profissionais do Nephilite (off_guard_block_ping/light/medium/heavy + stun p/ Colossal),
o MESMO pacote do "Blocking Idle (1h Weapon)" (off_guard_idle_01). Braço esquerdo refeito para o escudo no antebraço
(Shield_Guard_L + o deslocamento da mão do Nephilite no espaço do peito, por IK). Estados na layer Action Override.
1. [~] bloq-01-clipes (astra) — builder + 5 .anim. 01: braço copiado do Nephilite abria o escudo para fora (reprovado). 01b: escudo travado no peito girava/deitava com o tronco (reprovado). 01c: escudo no espaço do root, ok de frente, MAS antebraço atravessa a placa em Heavy/Colossal f2–6 (punho dobrado até 21°). .anim atuais = 01c (15:30). Próximo: 01d-punho (punho travado). Codex no limite até 17:32.
2. [ ] bloq-02-ligacao (sol) — estados no Humanoid.controller, reativar TakeBlockedDamageEffect, poise até o bloqueio, crossfade curto. Precisa de 01.
3. [ ] bloq-03-teste — Play: tocar as 5 reações no player com escudo, golpe duplo, inimigo/Orc batendo na guarda.

# Guard break (27/11/2026) — mesma árvore (feat/texturas-pinceladas), sem commit
Pedido: Guard_Break_01 no estilo das reações de bloqueio/Elden Ring. Fonte off_guard_break_01 (corpo intocado, sem amortecer torção);
braço = delta de músculo do Nephilite sobre Shield_Guard_L, cruzando para Shield_Carry_L no fim; punho travado (lição do 01d).
O usuário está escrevendo o código do guard break (tutorial) — árvore com 4 erros de compilação dele; não corrigir.
1. [x] gb-01-guard-break — Codex no limite (até 29/11 00:23); usuário pediu a animação já → Claude fez direto. k=1,0 passou de primeira;
   renders .boss/renders/guardbreak*.png revisados. Estado Guard_Break_01 na Action Override (→ Empty 0,9 / 0,25 s).
   O save do controller gravou junto os estados Block_* que o usuário tinha criado no Editor sem salvar.

# Água interativa (26/11/2026) — branch feat/otimizacao-de-desempenho (decisão do usuário)

Tutorial "Shader Graph Interactive Water" (Minions Art) aplicado ao SW3 do rio: só a parte de ondulação (refração, espuma
de borda e cor por profundidade o SW3 já tem). Decisão do usuário: integrar no SW3, sem trocar o shader do rio.
Sem câmera ortográfica/layer/particle system: anéis desenhados por CommandBuffer numa RT que segue a câmera.
1. [x] agua-01-ondas — Codex bateu o limite de uso; com autorização do usuário o Claude implementou direto. Feito: sistema + shaders + patch SW3 (interseção + emissão `_BrassRippleGlow` 0,35) + objeto `Ondas da Água`; orientação da RT ok; testado em Play (host, World_02, player no rio). Câmera via `PlayerCamera.instance` (a câmera do jogo não tem a tag MainCamera).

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

# Caminhos da vila (24/11/2026) — Scene_World_02
Malhas de caminho geradas fora do Editor por `caminhos_queimado.py` (porte Python do GeradorCaminhoCurvo.cs, no scratchpad da sessão).
O chão sob os caminhos é pintado com Dirt B (camada 1) no splat; é isso que bloqueia a grama de runtime.
1. [x] Caminhos Queimado 2/3/4 refeitos (sem sobreposição; o 2 contorna a casa) — feito pelo Claude antes do fim da exceção
2. [x] caminho-01-praca-leste (sol): regerar Caminho Casa Praca Leste saindo da ponta do toco leste + repintar splat (Dirt B nos traçados novos, grama nos antigos)
3. [x] agua-01-margem-rio (terra): listra azul na margem do rio = espuma de interseção larga (1,48 m > 0,7 m de profundidade) + malha acabando antes da linha d'água. Espuma 0,3 m e malha alargada até 66,8..77,2.

# Grama x player (24/11/2026)
Causa: GrassComputeScript coleta ShaderInteractor só no setup (antes do spawn de rede) e o Player só tinha esferas de 0,25 m nos dedos.
4. [x] grama-01-interacao (sol): registro dinâmico de interatores + cilindro vertical (altura) no compute + Player com 1 interator na raiz (r 0,6, h 1,0)

# Player nasce de costas (24/11/2026)
Causa: raiz do Player.prefab tem yaw 180° (de frente na tela de título); LoadGameDataFromCurrentCharacterData só trocava a posição.
5. [x] player-01-spawn-virado (luna): rotação identity ao carregar os dados no mundo (prefab intocado). Verificado em Play: yaw 0, câmera atrás, vila à frente.

# Entrada da arena do Gorvak (24/11/2026)
Problema: grama de runtime sobre o pátio/túnel do portão (splat = grama) e estrada chegando torta (yaw 147, dobra de 12° sem curva em (-15,9;126,4), peça Fim com frades encostada no pátio).
Solução: adro escalonado no gerador do portão + estrada 135° -> Curva45 (yaw 0) saindo em (-26,14;139,12) de frente para o adro + Dirt B sob adro/pátio/túnel/traçado novo.
6. [x] arena-01-adro-portao (terra): adro de 4 fileiras (6/8/10/10 lajes) com RNG próprio; backup + checagem de reprodutibilidade antes de regerar (FBX fora do git)
7. [x] arena-02-estrada-e-chao (sol; 02c/terra: terra da faixa antiga + static da vegetação da curva): retas P1..P3 em 135°, Curva45 nova, reta + Fim apagadas; splat; verificado em Play (capturas arena_entrada_*_final)
8. [x] arena-03-grama-rente (sol): usuário não quis clareira de terra. GrassRuntimeGen.areasSemGrama (caixas por Transform, sem Random) + 3 caixas
       sob "Grass System - Holder/Áreas Sem Grama" cobrindo as lajes (folga 0,15 m); retângulo de Dirt B revertido ao backup (só a faixa da estrada fica). Verificado em Play.

# Boss não enxerga o player (24/11/2026)
Causa: gatilho Event_Trigget _Wake_Orc_01 (z 151) fica a ~24 m do Orc (z 175); detectionRadius 15 -> boss acordava e ficava em Idle.
9. [x] boss-01-alvo-ao-acordar (terra): WakeBoss(CharacterManager target) + gatilho passa o PlayerManager. Verificado em Play: alvo a 24 m, Pursue, boss avança.

# Otimização de desempenho (24/11/2026) — branch `feat/otimizacao-de-desempenho`
Diagnóstico (Claude, Play Mode na Scene_World_02, Game view 4K): 11,29 M tris; 5.267 draw calls; 1.051 shadow casters; CPU main ~10,6 ms.
Árvores do terreno = 9,3 M tris (LODGroup de 1 nível). Sombras ~1,2 M tris/840 DC. Scripts/física baratos. Contexto comum: briefs/otim-00-contexto.md.
Medições em Play e capturas: Claude (o Codex só tem execute_code).
10. [x] otim-01-lod-arvores (sol/high; medido: tris 11,29 M -> 4,52 M; draw calls iguais ~5.256) — LOD1/LOD2 no Blender headless + LODGroup de 3 níveis nos prefabs. Paralelo com 11.
11. [x] otim-02-texturas (luna/low; 02b corrigiu Synty que o 1º relatório só alegou) — só .meta: comprimir HUD/Stone_Floor, Synty 4096 -> 2048. Sem Editor.
12. [x] otim-03-niveis-qualidade (sol/high; medido Alto 4,19 M tris/4.982 DC/739 sombras; Baixo 1,16 M/1.648/331) — níveis Alto/Médio/Baixo + URP assets + SSAO downsample + gancho da grama. Precisa de 10 fora do Editor.
13. [x] otim-04-menu-qualidade (sol/medium; + 03b/terra: fade da grama acompanha a escala em runtime; testado em Play, prefs de teste apagadas) — GraphicsQualityManager (F4, presets, limite de FPS, PlayerPrefs). Precisa de 12.
14. [x] otim-05-gpu-resident-drawer (astra/high; MEDIDO SEM GANHO: DC 5.031->5.806, CPU/GPU +1-2 ms -> revertido em 05b/terra + 05c/luna. Árvores do terreno fora do GRD) — ligar GRD/occlusion só se o Claude medir ganho. Precisa de 12.
15. [x] otim-06-personagens (sol/high; 06b pesos da cópia p/ build, 06c Animator.Rebind (T-pose achado em Play), 06d/terra OnDestroy; skinned visíveis 64->23) — juntar as SkinnedMeshRenderers ativas do Player/Enemy. Último (Editor).

# Hera das casas (24/11/2026) — mesma árvore de trabalho, NÃO misturar no commit da otimização
Pedido: "a vegetação das casas parece um musgo feio". Origem: `ivy()` em `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`
empilha arbustos Synty (Shrub_01/Bush_Part_04) achatados a cada 0,3 m. Só a Scene_World_02 usa os 6 FBX das casas; sem override de material na cena.
16. [x] hera-01/01b (sol/high) — folhas geométricas low poly: REJEITADAS (escuras/espetadas; depois "lagarta" verde). Não repetir.
17. [x] hera-02 (Codex sem cota às 22:33; usuário autorizou o Claude a implementar direto) — tufos de cartões com `LeafTexture2` +
    `Anime Foliage` (normais de almofada + oclusão por vértice), filho `SM_<casa>_Hera`, registro `OPEN` de janelas/porta/lampião/
    floreira, "dedos" que sobem e afinam em vãos estreitos, margem irregular nas aberturas. `M_Vil_HeraFolhas.mat` remapeado nos 6
    FBX (.meta externalObjects). Checagem (b) contra o HEAD passou (só `_Vegetacao`/`_Hera` mudam). Capturas `UIReview/Visual/hera6-*`.
    REJEITADO pelo usuário ("folhagem atirada"). Versão 04: ramos + folha por cartão com atlas `Hera_Folha.png`; capturas `hera8-*`. Pendente: aprovação.

# Detalhes das casas (24/11/2026, 23:15) — pedido: portas, janelas, floreiras + steampunk com função (sem engrenagem solta)
Contexto: briefs/det-00-contexto.md. Codex sem cota até 23:44 (det-01 agendado para 23:46).
18. [x] det-01-arquitetura (+01b retomada após o kill por memória, +01c telhadinho 2 águas e calhas) (sol/high) — janelas (grade, arco de pedra, mísulas, cortinas), porta (cobertura, postigo, espelho),
    lampião de latão, cantoneiras rebitadas, calhas/condutor de cobre. Copia 6 casas + moinho.
19. [x] det-02-floreiras (+02b cheias/flores maiores, 02c/02d/02e luna: cantos, densidade da solta, volume) (sol/high; precisa de 18) — caixa melhorada, folhagem de cartões (Hera_Folha), pendentes, flores (Flor_Atlas).
20. [x] det-03-unity (Claude; M_Vil_Flores + remaps feitos; capturas det6-*) — M_Vil_Flores + remaps (casas + SM_Floreira), reimport, capturas à noite antes de mostrar.
21. [x] det-03 (astra/high; interrompido por memória, 03b retomado) + det-03c (terra) — floreira de tábuas com texturas pintadas
    (Vaso_Madeira/Vaso_Terra, filtro Point, URP Lit), touceiras Folha_Vaso (M_Vil_FolhasVaso), flores agrupadas, cortinas com pregas,
    varão, laço e bandô (Cortina_Tecido). Materiais criados e remapeados pelo Claude. Capturas det8-*. Pendente: aprovação do usuário.
22. [x] det-04 (sol/high) — cortina DENTRO: fundo Janela emissivo, cortina/varão/bandô, vidro M_Vil_Vidro (URP Lit transparente, criado pelo Claude), caixilhos na frente, vão fechado em Madeira. Cortinas com material de dupla face (_Cull 0). Capturas vidro-*.
23. [x] correções do usuário (25/11): det-04b batente sem fresta (luna; geração falhou) + det-03d pendentes rentes + det-03e hastes sem bpy.ops (gerador travava >9 min; agora ~7 min) + det-04c esteio da empena contornando a janelinha (z-fighting com o vidro transparente). RANDSTATE ok; capturas fix-*.

# Roda d'água (25/11/2026) — pedido: "a água cai de cima? vem de onde? parece vidro; a roda mexe num tapete azul sobre pedra"
Contexto: briefs/det-00-contexto.md. Ciclo: bomba de éter -> caixa d'água na torre -> calha -> roda -> tanque de pedra.
24. [x] roda-01-gerador (sol/high; RANDSTATE 27/27, folgas 0; tris 26,7k->41,7k; renders .boss/roda/) — roda com pás radiais/caçambas, tanque com paredes e água funda, calha em U com água rasa,
    torre + caixa d'água, bomba com volante (filho `_Bomba`), `Pedra_Tanque.png`, filhos `_AguaTanque`/`_Bomba`. Copia 2 FBX.
25. [x] roda-02-unity (sol/high) + roda-03 (sol/medium: Cascata_Roda.mat sem depth/refração, Agua_Calha_Casa_Roda.mat com direção invertida, Espuma da queda) + roda-04 (luna/low: ondas off, cores claras). Capturas UIReview/Visual/roda/claude4_*. Pendente: aprovação do usuário. (precisa de 24) — M_Vil_PedraTanque + remaps (.meta), cascata SW3 na boca, respingos/névoa/ondas,
    sentido do giro, GiroContinuo no volante, apagar "Agua do tanque" da cena. Capturas à noite.
    Usuário (25/11): "não ficou bom, mas beleza" — seguiu para outro pedido.

# Props flutuando (25/11/2026) — pedido: "arrume esses props que estão flutuando" (fogueira da Vila Queimada)
26. [x] props-01-chao (sol/medium; alvos se apoiaram uns nos outros -> 01b) — assentar no chão os props da `História da Demo` (+2 cercas do spawn, caixote do Acampamento
    Orc) por raycast dos vértices de baixo contra terreno + colisores temporários; pilhas de tábuas como grupo com fogo/luz/fumaça.
27. [x] props-01b-apoios (sol/medium; 49/51 ok, fita 1 e corrente 3.1 com 1-2 cm aceitos) — alvos fora dos apoios; cerca (19,27.1) desenterrada; pilha 2 sai de cima da nota/poção.
28. [ ] props-02-porta-caida (terra/medium; 2ª rodada MORTA por falta de memória no meio da geração: door_at RUIN alterado e não verificado, FBX não copiados, _det_build sobrou) — porta caída das ruínas (door_at RUIN) deitada no chão; copia só *_Destruida alterados.
29. [x] props-01c-cercas (terra/medium; mourões a -0.03; captura cercas_depois.png) — 4 SM_Cerca_Madeira na ladeira inclinadas para acompanhar o terreno.

# Iluminação noturna (25/11/2026) — pedido: "luzes/props brilhantes não iluminam nada; quero testar mais escuro com as luzes iluminando"
Diagnóstico: AnimeFoliage sem luzes adicionais e com preenchimento fixo 0.65 (copas acesas à noite); lua 0.45 clareia tudo; luzes
pontuais fracas (int 1.4-3); janelas/tanque de cristal/runas sem luz.
30. [x] luz-01-folhagem (sol/high; dia idêntico 0,06%) — AnimeFoliage com laço Forward+ e global `_BrassFoliageNight`; campo `foliageNight` na WorldAtmosphere.
31. [x] luz-02-noite (sol/medium) + luz-02b (luna: perfil novo = Noite Vila Profile, Noite Profile original restaurado). Pendente: teste do usuário em Play. (precisa de 30) — cena: noite mais escura, luzes mais fortes, luzes novas nos emissivos, perfil de volume da noite; valores originais registrados.

# Poço e postes (25/11/2026) — pedido: grama atravessando o poço; corda presa no meio do balde; balde maciço; corda = cilindro; poste sobre a rua
32. [x] poco-01-balde-corda (sol/high; tris 1348->8940; mas a cena usa override SM_Poco_SemTampa.asset -> poco-03) — gerador: voltas de corda no sarilho, corda torcida tangente, balde de aduelas aberto com alça em arco.
33. [x] poco-02-grama-postes (terra/medium; poste (-2.4,26)->(-2.4,25.34) + luz; (2.4,34) não estava no caminho) — 2 áreas sem grama no poço; postes de (-2.4,26) e (2.4,34) fora dos caminhos (+ luzes).
34. [x] poco-03-boca-aberta (sol/medium; tris 8930; SM_Poco_SemTampa.asset sem uso). Pendente: teste do usuário em Play (grama). — gerador: tubo de pedra aberto em cima; cena volta ao mesh do FBX (sem override SemTampa).
35. [x] poco-04-corda-enrolada (sol/high; hélice 3 fios, 6,25k tris; FBX 9.326 tris). Pendente: aprovação do usuário. — usuário: corda que desce bonita, a enrolada 'horrenda' (12 toros); hélice contínua de corda torcida.

# Grama com manchas de cor (26/11/2026) — referência: reel do vanyakobernyk (Bevy)
Branch: feat/otimizacao-de-desempenho (decisão do usuário; commit só da grama, separado). Capturas "antes" em `UIReview/Visual/grama_antes_*`.
1. [x] grama-01-manchas-de-cor (Claude editou direto com autorização; Codex sem cota) — padrão escuro (0.45,0.70,0.68) = v2 — GrassLit.shader: 3 faixas de verde com borda toon no lugar da mancha única.
2. [ ] (opcional) mesmas manchas nas camadas de grama do terreno, só se a etapa 1 não bastar.
