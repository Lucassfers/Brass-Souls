AUTORIZAÇÃO: a árvore de trabalho tem muitas alterações locais do usuário (branch feat/visual-do-mundo), inclusive na própria Scene_World_02. Você está autorizado a trabalhar sobre elas. Não reverta, mova nem apague nada que já existe.

FERRAMENTAS: nesta sessão do `codex exec`, as ferramentas do `unityMCP` que alteram algo (manage_gameobject, manage_scene, manage_camera, refresh_unity...) são REJEITADAS por política de aprovação. Só `execute_code` e `script_apply_edits` estão aprovadas; leituras (`read_console`, resources) funcionam. Faça TODO o trabalho no Editor com `execute_code` (C# no Editor: `EditorSceneManager.OpenScene/MarkSceneDirty/SaveScene`, `PrefabUtility.InstantiatePrefab`, `AssetDatabase`, `AnimatorController.CreateAnimatorControllerAtPath`, câmera + RenderTexture + `File.WriteAllBytes` para as capturas). Divida em várias chamadas pequenas (um grupo por vez) e confira o console entre elas. Se `safety_checks` bloquear algo necessário, informe em vez de contornar.
O Editor está com `Scene_Main_Menu_01` aberta, sem Play. Os scripts `StoryUI`, `StoryNote`, `StoryTrigger` e `StoryDirector` já compilam.

Goal: Montar na `Assets/Scenes/Scene_World_02.unity`, pelo Editor (servidor MCP `unityMCP`), o cenário e a narrativa da demo "A Colheita de Pedraluz": vila queimada, rastro até a mina, batedor da Ordem, acampamento, arena com almas presas e o final com almas libertadas.

Antes de tudo:
- Leia `design.md` (topo, "Direção consolidada") e as seções "Cor", "Iluminação" e "Não faça" do fim. Mundo colorido, luz diurna neutra, sem dominante laranja; fogo é só luz local; azul de Éter `#4D94FF` (até `#D1F0FF`) é a única luz mágica.
- Confirme que os scripts de `Assets/Scripts/Story/` compilam (`read_console`). Abra a Scene_World_02; se outra cena estiver aberta com alterações não salvas, pare e informe.
- Leia a hierarquia real. Posições aproximadas (mundo; calculadas sem rotação dos pais, confirme): início do jogador em (0,0,0) no sul da vila; casas em (-4,0,18), (32,0,14), (34,0,37); `Casa em Ruina` (casa do protagonista) entre (-4..6, 0, 34..44); acampamento com `Fogueira` (-22,0,94), `Trolley` (-41..-46,0,98..102), `Gold_Mine` (-46,0,112); névoa (`Network Object Spawner (Fog Wall)`) em (-26,1,146); gatilho do boss (-26,1,151); spawner do boss `A.I Spawner (2)` (-26,0,175); caveiras da arena em (-38..-15, 0, 154..184).

O que montar — tudo NOVO fica sob um único root `História da Demo` (na origem) com os grupos abaixo:

1. `Interface` — GameObject com `StoryUI` (font = `Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD SDF.asset`) e `StoryDirector` (ui ligada; textos abaixo; `enableOnRelease`/`disableOnRelease` do item 6). Verifique com `TMP_FontAsset.HasCharacters` que todos os textos deste brief (acentos: ã õ á é í ó ú â ê ô ç, travessão, aspas) existem na fonte ou que ela é dinâmica. Se faltar glifo, NÃO altere a fonte: use a fonte padrão do TMP e informe.

2. `Vila Queimada` (manhã seguinte ao ataque):
   - 2-3 colunas de fumaça (`Assets/Synty/PolygonGeneric/Prefabs/FX/FX_Smoke_01.prefab`) saindo de casas e escombros, visíveis do início.
   - 2-3 focos pequenos de fogo (`FX_Fire_Card_Small_01.prefab` do mesmo pacote ou `Assets/Addons/Low Poly Fire Particles/Prefabs/`) sobre pilhas de tábuas/caixotes, cada um com Point Light quente pequena (range <= 6, sem sombra).
   - Escombros nas bordas: tábuas, caixotes tombados, sacos, barris (`Assets/Synty/PolygonGeneric/Prefabs/Props/`).
   - Frascos de Éter quebrados (`SM_Gen_Prop_Bottle_0X`, `SM_Gen_Prop_Potion_01`) no chão, 2 com brilho azul leve.
   - Dentro da `Casa em Ruina`: mesa e cadeira caídas, tábuas; é a casa do protagonista.
   - Correntes (`SM_Gen_Prop_Chain_0X`) arrastadas na terra, da casa em ruína até a saída norte da vila, apontando para o desfiladeiro (leitura de caminho).

3. `Batedor da Ordem` (NPC), na boca do desfiladeiro entre a vila e o acampamento, ao lado da estrada, encostado numa rocha, virado para quem chega da vila:
   - Escolha um preset `Assets/Synty/PolygonFantasyHeroCharacters/Prefabs/Characters_Presets/Chr_FantasyHero_Preset_N.prefab` que leia como batedor da Ordem do Vapor Arcano: couro e metal/latão, rosto visível, sem cara de vilão nem de aldeão. Mostre a escolha numa captura.
   - Novo AnimatorController `Assets/Art/Animations/NPC/Batedor_Ferido.controller`, um estado em loop. Primeira opção: `Assets/Addons/DoubleL/One Hand Up/Movement/Crouch/Idle/Idle/1Hand_Up_Crouch_Idle_1.fbx` (agachado, recuperando o fôlego). Se o rig não for Humanoid ou a pose quebrar, use `Assets/Addons/Kevin Iglesias/Human Animations/Animations/Male/Idles/HumanM@Idle02.fbx`. Não altere import settings de FBX de terceiros sem informar.
   - Componentes: `StoryNote` (interactableText "Falar", hostOnlyInteractable false, sem marker), Rigidbody cinemático no root, CapsuleCollider sólido no corpo, filho `Interactable Collider` no layer `Interactable` (12) com BoxCollider trigger ~3x2x3 — mesma estrutura de `Assets/Prefabs/Interactable Objects/Fog Wall Interactable.prefab`. SEM NetworkObject.
   - Ao lado: uma lanterna/peça de latão e uma Point Light quente pequena.

4. `Acampamento`:
   - Frascos (`SM_Gen_Prop_Potion_01`, `SM_Gen_Prop_Bottle_0X`) dentro e ao redor dos `Trolley`, com brilho azul.
   - "Máquina de extração" steampunk perto da `Gold_Mine`: canos e válvula (`Assets/Synty/PolygonGeneric/Prefabs/Building/SM_Gen_Bld_Pipe_*`, `SM_Gen_Bld_Pipe_Valve_01`) montados como um aparelho, com brilho azul na válvula. Fora da estrada.
   - Correntes no chão ligando a máquina à entrada da mina.
   - `StoryTrigger` na entrada do acampamento: BoxCollider trigger atravessando a estrada, layer `Event Trigger` (11), como `Assets/Prefabs/Event Triggers/Event_Trigget _Wake_Orc_01.prefab`.

5. `Arena`:
   - 3-4 âncoras (`SM_Gen_Prop_Chain_Anchor_01`) no chão com correntes apontando para onde o orc dorme (perto do spawner do boss). Não bloquear a área de luta.
   - 4-6 frascos de alma sobre plintos (`SM_Gen_Prop_Plinth_0X` + `SM_Gen_Prop_Potion_01`) na borda da arena, cada um com brilho azul (Point Light range <= 4, sem sombra). Os brilhos vão em `disableOnRelease`.
   - Opcional: Volume local (URP, BoxCollider trigger, blend distance ~10, prioridade acima do Global Volume do `Atmosphere - Clear Day`) que esfria e escurece de leve a arena (exposição ~-0,3; temperatura ~-10). Entregue captura com e sem; deixe ATIVO só se continuar colorido e legível.

6. `Almas Libertadas` (inativo no início, entra em `enableOnRelease`): partículas azul-ciano subindo de cada plinto, uma vez, ~6 s, contagem baixa. Use um efeito pronto dos pacotes de partícula do projeto (Eric VFX, JMO Cartoon FX Remaster, Sherbbs, Polygonal Particles) recolorido, ou um ParticleSystem simples.

7. `Pontos de História` — cada `StoryNote`: Rigidbody cinemático no root, filho trigger no layer 12 (~2 m), `marker` = brilho azul pequeno flutuando a ~0,5 m (partícula de baixa contagem ou sprite emissivo), interactableText "Examinar", hostOnlyInteractable false.

Textos (copie exatamente):

StoryDirector.openingLines:
- Na noite passada, os goblins desceram sobre Pedraluz com correntes e lanternas de Éter Negro.
- Não levaram ouro. Levaram almas.
- Seus vizinhos ainda andam pelas ruas, vazios, movidos pelo Éter.
- E sua irmã não está entre eles.

StoryDirector.afterOpening (speaker vazio): "Procure sua irmã. Comece pela sua casa, no fim da rua."

StoryDirector.endingLines:
- As correntes se partem. As almas de Pedraluz sobem, livres, e enfim descansam.
- Mas a dela não estava entre elas.
- Em algum lugar ao norte, alguém coleciona almas com Éter Negro.
- Você vai encontrá-lo.
endingFooter: "Fim da demonstração — obrigado por jogar"

Notas (StoryNote, speaker vazio):
- N1 `Nota - Casa` (dentro da Casa em Ruina): "A porta foi arrombada por fora. No chão, a fita de cabelo da sua irmã — e um rastro de luz azul que sai pela janela, rumo ao desfiladeiro."
- N2 `Nota - Frasco` (frasco quebrado no centro da vila): linha 1 "Um frasco de vidro rachado, ainda morno. Uma névoa azul se debate lá dentro e se apaga." linha 2 "Éter Negro. Era assim que arrancavam as almas."
- N3 `Nota - Correntes` (saída norte da vila): "Marcas de correntes na terra, todas na mesma direção: o desfiladeiro e a velha mina."
- N4 `Nota - Carrinhos` (nos Trolley): "Carrinhos cheios de frascos. Em cada vidro, um nome riscado à faca. Você reconhece todos."
- N5 `Nota - Bilhete` (perto da máquina/mina): linha 1 "Um bilhete com o selo de um olho em chamas azuis:" linha 2 "\"As almas claras seguem para o Mestre. O resto fica com o Guardião.\""
- N6 `Nota - Névoa` (antes da névoa, sem bloquear a passagem nem o "Atravessar"): "Correntes de Éter atravessam a névoa e somem do outro lado. Algo enorme respira lá dentro."

Batedor (speaker "Batedor da Ordem"):
1. "Você ainda tem alma... Que bom. Sou batedor da Ordem do Vapor Arcano. Chegamos tarde."
2. "Os goblins prendem almas em frascos de Éter e as entregam a alguém que nunca mostra o rosto."
3. "As almas da sua vila estão na mina. Uma fera acorrentada guarda a colheita. Se ela cair, as correntes se partem."
4. "Uma alma clara partiu numa carroça ao amanhecer, rumo ao norte... Primeiro, sobreviva à mina. Eu vou chamar a Ordem."

StoryTrigger do acampamento (speaker vazio): "O ar pesa perto da mina. O Éter zumbe nos ouvidos."

Prefabs (únicas alterações fora da cena; informe valor original -> novo):
- `Assets/Prefabs/Characters/Orc_Warrior_Boss.prefab`: `characterName` "Rogério, o Orc" -> "Gorvak, o Guardião Acorrentado".
- `Assets/Prefabs/Characters/Enemy.prefab`: `characterName` "" -> "Aldeão Desalmado".

Rules:
- Não mova, renomeie nem apague objetos existentes. Não adicione NetworkObject. Não rebake NavMesh.
- Estrada livre: props nas bordas; props decorativos pequenos sem collider (remova o collider da instância se o prefab tiver); nada grande na estrada nem no espaço de luta da arena. Se algo precisar ficar no caminho, informe.
- No máximo 14 Point Lights novas, todas sem sombra. Partículas com contagem baixa.
- Não altere ProjectSettings, pipeline, Atmosphere, materiais compartilhados nem scripts. Nada de git além de `git status`/`git diff --stat` para conferir.
- Salve a cena no fim.

Capturas (1600x900, com pós-processamento: câmera temporária com `renderPostProcessing`, renderizar num RenderTexture e gravar PNG; para a grama aparecer, atribuir por reflexão o `m_MainCamera` do `GrassComputeScript` e chamar `Update` antes do `Render`; apague a câmera temporária depois). Salve em `UIReview/Visual/historia_NN_nome.png`:
01 início do jogador olhando a estrada (fumaça visível); 02 dentro da casa em ruína; 03 batedor de perto (altura de jogador); 04 acampamento; 05 máquina de extração; 06 névoa vista de fora; 07 arena com frascos; 08 arena com Volume local desligado (se fez o opcional); 09 almas libertadas ativas por um instante (desative de novo depois).

Done when:
- Console sem erros novos; cena salva; `manage_scene validate` sem referências quebradas.
- `git diff --stat` mostra só: Scene_World_02.unity, Orc_Warrior_Boss.prefab, Enemy.prefab e arquivos novos (controller do NPC e o que você criou).
- Responda com: lista do que criou por grupo, prefabs alterados (original -> novo), preset escolhido e animação usada, nº de luzes novas, se o Volume local ficou ativo, e os caminhos das capturas.
