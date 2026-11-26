Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: as árvores do terreno ganham LOD1 e LOD2 (mais leves) e o LODGroup dos 3 prefabs passa a ter 3 níveis, com sumiço quando ficarem pequenas na tela. De perto (LOD0), o visual não muda.

Files (só estes):
- criar `ArtSource/Trees/build_tree_lods.py` (Blender headless)
- criar `Assets/Art/Environment/Trees/Models/Arvore_Genshin_{A,B,C}_LOD1.fbx` e `_LOD2.fbx` (+ .meta gerados pela Unity)
- alterar `Assets/Art/Environment/Trees/Arvore Genshin A.prefab`, `B.prefab`, `C.prefab`
- criar `.boss/renders/otim-lod-{A,B,C}.png`
NÃO altere: `ArtSource/Trees/Arvore_Genshin.blend` (abra, nunca salve), `build_genshin_tree.py`, os FBX/metas existentes, materiais, cenas, TerrainData.

Blender (5.3): `"D:\Steam\steamapps\common\Blender\blender.exe" -b ArtSource/Trees/Arvore_Genshin.blend --python-exit-code 1 --python ArtSource/Trees/build_tree_lods.py`
- O .blend tem as cenas `Tree_A/B/C` com `Trunk_<K>` e `Leaves_<K>` (veja `build_genshin_tree.py`: `main`, `export_fbx`, `inspect_tree`).
  Exporte cada LOD com EXATAMENTE as mesmas opções de `export_fbx` (eixos, escala, normais custom), para alinhar com o LOD0.
  Objetos no FBX: `Trunk_<K>_LOD1`, `Leaves_<K>_LOD1` (idem LOD2).
- Folhas são cartões (quads soltos): NÃO use Decimate nelas. Remova um subconjunto determinístico de cartões (ilhas soltas) por
  semente fixa ou passo de índice: manter ~45% no LOD1 e ~18% no LOD2. Escale cada cartão restante em torno do próprio centro
  (~1,35x no LOD1, ~1,8x no LOD2) para manter a copa cheia de longe. A regra "nunca escalar cartões" do gerador vale só para o LOD0.
  Preserve UVs, cor de vértice (canal R) e normais custom.
- Tronco: Decimate (Collapse) ~0,4 no LOD1 e ~0,15 no LOD2, sem buracos visíveis.
- Metas: tris do LOD1 ≤ 45% e do LOD2 ≤ 18% do total do LOD0 (tronco + folhas); bounds de cada LOD a ±5% dos do LOD0.
  O script imprime um JSON por árvore (tris por LOD, bounds) e falha (exit 1) se uma meta não bater.
- Render Workbench (como o gerador): LOD0 | LOD1 | LOD2 lado a lado, câmera a ~30 m, fundo claro -> `.boss/renders/otim-lod-<K>.png`.

Unity (via `execute_code`):
- Depois do `AssetDatabase.Refresh()`, copie para os 6 FBX novos as opções de importação de `Arvore_Genshin_A.fbx` (ModelImporter:
  escala, `useFileScale`, normais/tangentes, `materialImportMode`, `isReadable`, `meshCompression`, animação/rig desligados).
- Em cada prefab (`PrefabUtility.LoadPrefabContents` -> `SaveAsPrefabAsset` -> `UnloadPrefabContents`): crie os filhos
  `Trunk_LOD1`, `Leaves_LOD1`, `Trunk_LOD2`, `Leaves_LOD2` com o mesmo transform local dos filhos `Trunk`/`Leaves` atuais,
  os mesmos materiais e o mesmo layer/tag/static flags.
  Sombra: LOD0 e LOD1 projetam (como hoje); LOD2 `ShadowCastingMode.Off`.
- LODGroup: 3 níveis, `fadeMode = None`, `RecalculateBounds()`. Limiares calculados com `LODGroup.size`, FOV vertical 60° e `lodBias` 2,
  sabendo que a altura relativa efetiva = lodBias * size / (2 * d * tan(fov/2)):
  LOD0 até ~45 m, LOD1 até ~120 m, LOD2 até ~260 m, culled depois disso. Informe no relatório os 3 valores de `screenRelativeTransitionHeight` usados.

Done when:
- Blender sai com código 0 e o JSON mostra as metas batidas para A, B e C.
- `execute_code` lista, por prefab: 3 LODs, renderers não nulos, tris por LOD, LOD2 sem sombra, e `EditorUtility.scriptCompilationFailed == false`.
- `git status --short` mostra só os arquivos listados em Files (+ seus .meta).
