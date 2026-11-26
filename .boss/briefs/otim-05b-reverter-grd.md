Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: reverter o GPU Resident Drawer ligado no otim-05. O Claude mediu em Play (nível Alto, Scene_World_02): com GRD, os draw calls
subiram de 5.031 para 5.806 e CPU e GPU pioraram ~1–2 ms. Não compensa nesta cena.

Files (só estes):
- `Assets/Settings/PC_RPAsset.asset`, `Assets/Settings/PC_RPAsset_Medio.asset`, `Assets/Settings/PC_RPAsset_Baixo.asset`
- `ProjectSettings/GraphicsSettings.asset`

O que fazer (via `execute_code`, pela API da Unity, do mesmo jeito que o otim-05 aplicou; veja como foi feito no fim de `.boss/logs/otim-05.log`.
Não edite esses arquivos como texto, porque a Unity mantém ProjectSettings em memória e sobrescreveria):
- Nos 3 URP assets: `gpuResidentDrawerMode` -> `Disabled` (0) e `gpuResidentDrawerEnableOcclusionCullingInCameras` -> false (0).
  Salve só cada um deles (`EditorUtility.SetDirty` + `AssetDatabase.SaveAssetIfDirty`). Não mexa em nenhum outro campo.
- GraphicsSettings: `m_BrgStripping` 2 -> 0, persistido sem salvar outros assets pendentes.

Done when:
- `git diff ProjectSettings/GraphicsSettings.asset` vazio.
- `git diff Assets/Settings/PC_RPAsset.asset` mostra só as duas mudanças do otim-03 (`m_ShadowCascadeCount 4->2`, `m_SoftShadowQuality 3->2`).
- `grep -n "m_GPUResidentDrawerMode\|m_GPUResidentDrawerEnableOcclusionCullingInCameras"` nos 3 assets mostra 0 em todos.
