# trees-04-unity — shader de folhas recortadas + prefabs + terreno

Autorizado trabalhar sobre a árvore suja. Sem git add/commit/checkout/reset.
Trabalho de Editor: faça via unityMCP `execute_code` (C# no Editor); outras ferramentas do unityMCP são rejeitadas.
`ready_for_tools:false` com `stale_status` não bloqueia: confira EditorApplication.isCompiling/isPlaying.
Edição de arquivos de texto (shader) pode ser feita direto no disco; depois force reimport via execute_code
(AssetDatabase.ImportAsset ... ForceUpdate) e confira ShaderUtil.ShaderHasError + ShaderUtil.GetShaderMessages.

Entradas (geradas na etapa anterior): `Assets/Art/Environment/Trees/Models/Arvore_Genshin_A.fbx`, `_B.fbx`
(objetos `Trunk` e `Leaves`; Leaves com normais personalizadas copiadas de esferas e vertex color R = oclusão),
`Assets/Art/Environment/Trees/Textures/Leaf_Cluster.png` (RGBA, tons de cinza, folhas recortadas por alpha).

## 1. Import settings
- FBX: Normals = **Import** (NUNCA Calculate, senão perde o truque), Tangents = None ou Calculate, materiais: None
  (usaremos os nossos), Read/Write off, escala 1. Generate Lightmap UVs off.
- Leaf_Cluster.png: sRGB on, Alpha Is Transparency on, mipmaps on com "Mip Maps Preserve Coverage" (alpha cutoff 0,5),
  Wrap Clamp, filtro Bilinear, max 512.

## 2. Shader `Assets/Art/Environment/Shaders/AnimeFoliage.shader`
Acrescente modo de folhas por cartão SEM quebrar o uso atual (pinheiro anime usa este shader sem textura):
- `_BaseMap` (default "white") e `_Cutoff` (0,5), toggle `[Toggle(_LEAF_CARDS)] _LeafCards` (default 0).
- Com _LEAF_CARDS: clip(alpha - _Cutoff) no Forward, ShadowCaster e DepthOnly (e DepthNormals se existir);
  Cull Off em todos os passes (use propriedade `_Cull` com default 2 = Back e o material de folha seta 0).
- Use a normal do mesh (as normais importadas) para a luz — NÃO normal de face; para a face de trás, não inverta a
  normal (a copa deve ser iluminada como esfera).
- Multiplique a cor pela vertex color R (oclusão) com força `_VertexOcclusion` (0,6) — só quando _LEAF_CARDS.
- Sombra recebida nas folhas deve ser suave: aplicar `_ReceivedShadowStrength` (0,6) para a sombra própria da copa não
  virar ruído granulado.
- Mantenha as faixas toon, sombra verde-azulada, gradiente vertical, subsurface e rim já existentes.
- Sem palavras reservadas HLSL (`point`, `line`, `sample`).

## 3. Materiais e prefabs (pasta `Assets/Art/Environment/Trees/`)
- `Arvore Genshin Folhas.mat`: AnimeFoliage, _LeafCards=1, _Cull=0, _BaseMap=Leaf_Cluster, cores verdes vivas no
  estilo Genshin (claro amarelado no topo, base verde média, sombra verde-azulada) e alpha clipping ligado
  (renderQueue AlphaTest 2450).
- `Arvore Genshin Tronco.mat`: AnimeFoliage (ou o mesmo do tronco anime existente) marrom quente (~0.42,0.28,0.18).
- Prefabs `Arvore Genshin A.prefab` e `Arvore Genshin B.prefab` a partir dos FBX, com os materiais acima,
  sem colliders extras além de um CapsuleCollider no tronco (raio ~0,25, altura do tronco), layer igual aos prefabs
  `Arvore Anime Redonda A/B`. Copie deles qualquer outra configuração relevante (static flags, shadow casting).
- Valide que o prefab é aceito como tree prototype do Terrain (só MeshRenderer/LODGroup; sem scripts).

## 4. Terreno (Scene_World_02 já aberta; se não, abrir com EditorSceneManager.OpenScene)
TerrainData `Assets/Scenes/Scene_World_02/Terrain_Mapa_Novo.asset`: troque somente o prefab dos prototypes
[0] Arvore Anime Redonda A -> Arvore Genshin A e [1] Arvore Anime Redonda B -> Arvore Genshin B. [2] Pinheiro Anime fica.
RefreshPrototypes, Flush, SetDirty, SaveAssets. treeInstanceCount deve continuar 535. NÃO salve a cena.

## Critério
Shader sem erros, console sem erros novos, prefabs criados, terreno trocado. Liste tudo que criou/alterou.
