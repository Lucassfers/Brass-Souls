Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: importar as texturas novas do vilarejo na Unity, criar os materiais das variantes B/C e distribuir as variantes
A/B/C entre as casas da Scene_World_02.

Files (criar/alterar SÓ estes):
- Assets/Art/Models/Vilarejo/Materiais/Vil_{Reboco,RebocoSujo,Madeira,Telhado}_{B,C}.png.meta (gerados pela Unity no import)
- Assets/Art/Models/Vilarejo/Materiais/M_Vil_{Reboco,RebocoSujo,Madeira,Telhado}_{B,C}.mat (+ .meta)
- Assets/Scenes/Scene_World_02.unity (só overrides de material nos MeshRenderers das casas)
- .boss/pincel/variantes.json
NÃO mexa nos .meta dos FBX, nos M_Vil_*.mat existentes, nem em outros assets.

Unity: Editor aberto, fora do Play. Use SÓ a ferramenta unityMCP `execute_code` (C# no Editor); as outras são rejeitadas
no codex exec. ready_for_tools:false com stale_status não bloqueia: confira EditorApplication.isCompiling/isPlaying.
NUNCA entre em Play Mode (prende a porta 7777 do Netcode).

Passos:
1. AssetDatabase.Refresh(). Para cada Vil_X_B/C.png, copie do TextureImporter de Vil_X.png: filterMode, wrapMode,
   mipmapEnabled, sRGBTexture, maxTextureSize, textureCompression, npotScale, alphaSource; SaveAndReimport.
2. Para cada X em Reboco, RebocoSujo, Madeira, Telhado e V em B, C: se M_Vil_X_V.mat já existir, pare e reporte;
   senão AssetDatabase.CopyAsset(M_Vil_X.mat -> M_Vil_X_V.mat) e troque _BaseMap (e _MainTex, se existir) para Vil_X_V.png.
   Confira que tiling/offset ficaram iguais ao original.
3. Abra Assets/Scenes/Scene_World_02.unity. Ache as instâncias de prefab de SM_Casa_Grande, SM_Casa_Pequena,
   SM_Casa_Roda_Dagua e das três _Destruida (são 10 instâncias). Ordene por posição (x, depois z). Para cada instância i,
   variante do reboco = "ABC"[i % 3], do telhado = "ABC"[(i + 1) % 3], da madeira = "ABC"[(i + 2) % 3]
   (A = material original, não mexe). Em TODOS os MeshRenderers da instância (filhos incluídos), troque em sharedMaterials
   cada slot que seja M_Vil_Reboco / M_Vil_RebocoSujo / M_Vil_Madeira / M_Vil_Telhado pela variante sorteada.
   Use Undo.RecordObject + PrefabUtility.RecordPrefabInstancePropertyModifications. Garanta que duas casas vizinhas
   (as 2 mais próximas de cada uma) não fiquem com o MESMO reboco; se ficarem, troque a variante de uma delas.
4. EditorSceneManager.SaveScene. Grave .boss/pincel/variantes.json: [{instancia, posicao, reboco, telhado, madeira}].
5. Leia o console (erros/avisos novos) pelo execute_code ou reporte que não conseguiu.

Done when: os 8 .mat existem com a textura certa; variantes.json tem 10 instâncias e mostra as 3 variantes usadas em reboco
e telhado; `git diff --stat -- Assets/Scenes/Scene_World_02.unity` mostra só overrides (sem objetos movidos/apagados:
confira que o diff não tem m_LocalPosition/m_LocalRotation novos); entre os arquivos que VOCÊ criou/alterou só há os de Files
(outro Codex está regerando Vil_*.png e outras texturas em paralelo: ignore essas mudanças, não reverta nada).
