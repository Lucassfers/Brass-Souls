# tex-03 — Unity: materiais texturizados do vilarejo, remap nos FBX e caminhos gerados

Leia antes `.boss/briefs/tex-00-contexto.md` (regras e TABELA). Pré-requisitos já feitos: PNGs `Materiais/Vil_*.png` (tex-01) e FBX com UV
em metros copiados (tex-02).

## Regras do Editor
- Só via unityMCP `execute_code` (C# 6 / codedom: sem `out var`, sem interpolação `$""`). Use `UnityEngine.Object` explícito.
- `ready_for_tools: false` / `stale_status` em `mcpforunity://editor/state` NÃO bloqueia: confira `EditorApplication.isCompiling` e
  `isPlaying` (tem de estar fora do Play; se estiver em Play, pare e relate).
- Cena aberta: `Assets/Scenes/Scene_World_02.unity`. Não mexa em seleção, câmera, objetos ou componentes fora do item 4.

## Files (só estes)
- Novos `Assets/Art/Models/Vilarejo/Materiais/M_Vil_<Material>.mat` (um por linha da tabela). Se algum já existir, PARE e relate.
- `.meta` dos PNG `Vil_*.png` (configuração de import).
- `.meta` dos FBX do vilarejo que tenham algum desses materiais embutidos: `Assets/Art/Models/Vilarejo/SM_*.fbx.meta` e
  `Assets/Art/Models/Vilarejo/Estrada/*.fbx.meta` (NUNCA `Marcos/`).
- As 11 malhas `Assets/Art/Models/Vilarejo/Estrada/Gerados/*.asset` e `Assets/Scenes/Scene_World_02.unity` (só item 4).
- Backup ANTES de mudar: copie todos os .meta de FBX e as 11 .asset para `.boss/tex/backup-unity/` (System.IO.File.Copy).

## 1. Import das texturas
Para cada `Vil_*.png`: TextureImporter igual ao `Materiais/Vaso_Madeira.png.meta` aprovado: Default, sRGB, mipmaps ligados,
filterMode Point, wrap Repeat, aniso 1, compressão Normal Quality (Compressed), maxTextureSize = tamanho do PNG. SaveAndReimport.

## 2. Materiais
Para cada linha: fonte = material embutido `M_Vil_<Material>` de um FBX do vilarejo (LoadAllAssetsAtPath). Se o mesmo nome tiver
cor/smoothness diferentes entre FBX, relate (use o mais comum). `new Material(fonte)`; `_BaseMap` e `_MainTex` = textura;
`_BaseColor` e `_Color` = branco; escala de `_BaseMap` e `_MainTex` = 1 / tile (m) da tabela (Telhado = 1); offset 0. Mantenha shader,
smoothness, metallic e emissão da fonte. `AssetDatabase.CreateAsset` em `Materiais/M_Vil_<Material>.mat`.

## 3. Remap
Para cada FBX do vilarejo (SM_*.fbx e Estrada/*.fbx) que contenha embutido algum material da tabela:
`importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "M_Vil_<Material>"), mat)`; mantenha os remaps
existentes (cortinas, vidro, vaso, folhas...). SaveAndReimport.

## 4. Caminhos gerados (cena)
Os 11 objetos sob "Mapa Novo" cujo MeshFilter usa `Estrada/Gerados/*.asset` ("Caminho Casa Oeste 1", "Caminho Queimado 1"...) não têm
UV e referenciam direto materiais EMBUTIDOS de `Estrada/SM_Caminho_Pedras*.fbx` (que somem com o remap).
- Antes: se a cena já estiver suja (`scene.isDirty`), PARE e relate (não salvar mudança alheia). Registre em
  `.boss/tex/unity-antes.json` objeto -> nomes dos materiais.
- UV0 por vértice: projeção de caixa pela normal do vértice, coordenadas da malha em metros (Unity Y-up: normal dominante Y ->
  (x, z); X -> (z, y); Z -> (x, y)). `mesh.uv = ...; EditorUtility.SetDirty(mesh)`; `AssetDatabase.SaveAssets()`.
- Troque cada material pelo .mat externo de mesmo nome (`M_Vil_Rejunte`, `M_Vil_Pedra`, `M_Vil_PedraEscura`, `M_Vil_Terra`).
  `EditorSceneManager.MarkSceneDirty` + `SaveScene`.

## 5. Checagens (imprima)
- Lista dos .mat criados com textura, escala, smoothness.
- Por FBX: remaps adicionados.
- Na Scene_World_02: zero renderers com slot de material nulo que antes não era nulo; zero renderers usando material EMBUTIDO da
  tabela (fora de `Marcos/`); contagem de renderers por material novo.
- Varredura de TEXTO em `Assets/Scenes/Scene_World_01.unity` e em todos os `.prefab` de `Assets/` por GUIDs dos FBX do vilarejo em
  contexto de material (`m_Materials` ou `propertyPath: m_Materials`): só relate, não edite.
- `read_console`: zero erros novos.
Sem capturas (o Claude faz).
