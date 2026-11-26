Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: o PC passa a ter três níveis de qualidade nativos da Unity ("Baixo", "Médio", "Alto"), cada um com seu URP asset, mais um gancho estático para a distância da grama. O menu que troca de nível é outro brief; aqui são só assets e o gancho.

Files (só estes):
- `ProjectSettings/QualitySettings.asset`
- `Assets/Settings/PC_RPAsset.asset` (vira o "Alto")
- criar `Assets/Settings/PC_RPAsset_Medio.asset` e `PC_RPAsset_Baixo.asset` (+ .meta) com `AssetDatabase.CopyAsset` de `PC_RPAsset.asset`
- `Assets/Settings/PC_Renderer.asset`
- criar `Assets/Settings/PC_Renderer_Baixo.asset` (+ .meta) com `AssetDatabase.CopyAsset` de `PC_Renderer.asset` (mantém a feature da água)
- `Assets/Tools/GrassTool MinionsART/GrassComputeScript.cs`
NÃO mexa no nível "Mobile", em `Mobile_RPAsset`/`Mobile_Renderer`, em cenas, prefabs ou no `Grass Settings.asset`.

QualitySettings (use `execute_code`; edição de YAML só se a API não der conta; mantenha "Mobile" no índice 0 e o atual "PC" no índice 1):
- Renomeie "PC" para "Alto". Adicione "Médio" e "Baixo" depois dele (cópias do Alto), com `excludedTargetPlatforms` Android e iPhone.
- O nível padrão do Standalone continua sendo o índice 1 (Alto). No fim, `m_CurrentQuality` volta a ser 1.
- `terrainQualityOverrides` = TreeDistance | DetailDistance (confira os valores do enum `TerrainQualityOverrides` por reflexão).

| campo | Alto | Médio | Baixo |
|---|---|---|---|
| URP asset | PC_RPAsset | PC_RPAsset_Medio | PC_RPAsset_Baixo |
| renderScale | 1 | 0,8 | 0,67 |
| upscalingFilter | Auto (como está) | FSR | FSR |
| shadowDistance | 50 | 40 | 30 |
| shadowCascadeCount | 2 (era 4; split 0,25) | 2 | 1 |
| soft shadows | ligadas, qualidade Medium (era High) | ligadas, Low | desligadas |
| mainLightShadowmapResolution | 2048 | 2048 | 1024 |
| renderer | PC_Renderer | PC_Renderer | PC_Renderer_Baixo |
| terrainTreeDistance | 200 | 150 | 110 |
| terrainDetailDistance | 55 | 45 | 30 |
| lodBias | 2 | 1,5 | 1 |
| vSyncCount | 1 | 1 | 1 |

Confira por reflexão os enums `UpscalingFilterSelection` e `SoftShadowQuality` do URP 17.3 antes de gravar números.

Renderers:
- `PC_Renderer`: SSAO com `Downsample` ligado (era 0). Nada mais.
- `PC_Renderer_Baixo`: igual ao PC_Renderer, mas com a feature SSAO desativada (`m_Active: 0`).

Grama (`GrassComputeScript.cs`), mudança mínima:
- `public static float DrawDistanceScale = 1f;` com um comentário de uma linha: o controle de qualidade gráfica ajusta esse valor.
- Toda leitura de `currentPresets.maxDrawDistance` e `currentPresets.minFadeDistance` usada para o far plane e para `_MinFadeDist`/`_MaxFadeDist`
  passa a multiplicar por `Mathf.Max(0.1f, DrawDistanceScale)`. Os valores fixos de 40/50 do modo rápido ficam como estão.

Done when (`execute_code`):
- Para cada nível de PC: `SetQualityLevel(i, true)`, imprime o nome, o nome de `QualitySettings.renderPipeline` e os valores da tabela lidos de volta
  (renderScale, upscalingFilter, shadowDistance, shadowCascadeCount, soft shadows, shadowmap, renderer e SSAO ativo, terrain overrides, lodBias, vSync).
  Ao final, volte para o índice 1 e confirme que `QualitySettings.GetQualityLevel() == 1`.
- `EditorUtility.scriptCompilationFailed == false`.
- `git status --short` mostra só os arquivos de Files.
