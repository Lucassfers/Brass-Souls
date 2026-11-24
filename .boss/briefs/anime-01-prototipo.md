AUTORIZAÇÃO: há alterações locais do usuário; trabalhe sobre elas. Este brief só CRIA arquivos novos; não altera nenhum asset existente.

PRAZO DURO: o computador desliga sozinho às 02:30. Rode `Get-Date` de tempos em tempos. Às 02:15, pare onde estiver: deixe a Unity sem cena suja (reabra `Assets/Scenes/Scene_Main_Menu_01.unity` SEM salvar a Scene_World_02) e reporte o que ficou pronto e o que falta. Priorize a Parte 1.

FERRAMENTAS: no `codex exec` só `execute_code` (e leituras do `unityMCP`) são aprovadas; faça o trabalho de Editor por `execute_code` (`AssetDatabase.Refresh()` para importar/compilar). `ready_for_tools: false` com `stale_status` NÃO bloqueia: use `EditorApplication.isCompiling`. Python: use o mesmo interpretador que roda `Assets/Art/Environment/Textures/generate_environment_textures.py`.

Contexto: o usuário acha que árvores e terreno do mapa novo não têm cara de anime (referência: Genshin Impact, só inspiração — `design.md`, topo e seção "Cor/Iluminação"). Diagnóstico do Claude:
- Árvores: 535 instâncias de terreno de `Assets/PolyNext/Low Poly Orc Warrior/Environment/Prefabs/Tree1..3.prefab` (pinheiros facetados, quase pretos, shader `Environment_Colorize_shader`).
- Chão: `generate_environment_textures.py` gera facetas Voronoi de ~0,135 m em 4 tons chapados + pontinhos -> ruído fino de camuflagem.
- Iluminação realista, sombras escuras; falta toon.

Parte 1 — árvore anime (prioridade)
- Shader `Assets/Art/Environment/Shaders/AnimeFoliage.shader` (URP 17, HLSL à mão, mesma estrutura dos shaders vizinhos `WorldTriplanarLit.shader`/`GrassLit.shader`): meio-lambert -> rampa de 2-3 faixas com transição curta (smoothstep), `_ShadowColor` azul-esverdeado (nunca preto), gradiente vertical de cor da copa (topo verde-amarelado claro -> base verde médio), rim light suave, recebe sombra da luz principal (suavizada), fog. Vento leve no vértice proporcional à altura. Passes: ForwardLit, ShadowCaster, DepthOnly, DepthNormals. Cores vivas que combinem com a grama 3D atual.
- Editor script `Assets/Art/Environment/Trees/Editor/AnimeTreeBuilder.cs` (menu `Tools/Brass Souls/Árvores Anime/Gerar`) que gera malhas `.asset`, materiais e prefabs em `Assets/Art/Environment/Trees/`:
  - `Arvore Anime Redonda A` (~7 m) e `B` (~10 m): copa = 6-9 blobs low poly (icosfera deformada) formando uma nuvem arredondada; NORMAIS ESFÉRICAS a partir do centro da copa (sombreamento de nuvem, não facetado); vertex color com AO por altura. Tronco cônico 6-8 lados, levemente curvo, 2-3 galhos curtos entrando na copa.
  - `Pinheiro Anime` (~10 m): 3-4 "saias" arredondadas empilhadas, normais suavizadas por camada, mesmo shader.
  - Tronco: material próprio (marrom quente) com o mesmo shader ou variante.
  - Prefabs compatíveis com Terrain Trees (MeshRenderer simples, sem LODGroup obrigatório, pivô na base).
  - Self-check no próprio script: após gerar, assert de malha não vazia, normais normalizadas e bounds com base em y≈0.

Parte 2 — chão anime (se sobrar tempo)
- Script NOVO `Assets/Art/Environment/Textures/generate_anime_textures.py` (não altere o gerador atual): `Grass_Anime_Albedo.png` e `Soil_Anime_Albedo.png` (+ normal quase plana), 8 m por textura, 64 px/m, tileáveis. Baixa frequência: manchas grandes e suaves (3-8 m), 2-3 tons próximos com transição suave, contraste baixo; detalhe raro e pintado (florzinhas esparsas na grama, poucas pedrinhas na terra). Sem facetas Voronoi miúdas.
- Terrain layers NOVAS `Assets/Art/Environment/Terrain/Grass Anime.terrainlayer` e `Dirt Anime.terrainlayer` (copie as configs de `Grass A`/`Dirt A`, trocando as texturas).

Comparação (sem salvar NADA na cena nem no TerrainData)
- Abra a Scene_World_02 (se outra cena estiver suja, pare). Para trocar árvores/camadas use um CLONE: `var clone = Object.Instantiate(terrain.terrainData)`, atribua ao `Terrain` e ao `TerrainCollider`, modifique o clone, capture, e restaure o `TerrainData` original. Nunca chame `AssetDatabase.SaveAssets` nem salve a cena. No fim, reabra o menu sem salvar.
- No clone, troque os protótipos de árvore: Tree1/Tree2 -> Redonda A/B, Tree3 -> Pinheiro Anime (mantém posições).
- Capturas (método da memória: câmera temporária com pós-processamento + RenderTexture; grama via `m_MainCamera` do `GrassComputeScript` + `Update`) em `UIReview/Visual/`, duas vistas — (1) a da `historia_01_inicio.png` e (2) do alto da vila olhando o vale como `anti_w2_vila_alto.png`:
  `anime_v1_A_atual.png`, `anime_v1_B_arvores.png`, `anime_v1_C_arvores_chao.png`, e o mesmo com `v2`. Mais `anime_arvores_closeup.png`: as 3 árvores novas lado a lado ao lado de um pinheiro atual, a ~15 m, altura de jogador.

Rules: só arquivos novos (listados acima e seus .meta). Não altere texturas, terrain layers, materiais, prefabs, cenas ou settings existentes. Não instale pacotes. Nada de git além de `git status --short`.

Done when: shader compila sem erro no console; o menu gera os prefabs; capturas existem; a Unity termina com a Scene_World_02 sem alterações salvas (`git status --short` não mostra Scene_World_02 nem Terrain_Mapa_Novo.asset com data nova). Responda com caminhos, o que ficou pronto e o que faltou.
