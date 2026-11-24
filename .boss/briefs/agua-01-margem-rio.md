Goal: tirar a listra azul clara nas margens do rio da Scene_World_02 (espuma de interseção larga demais + malha da água acabando antes da linha d'água).

Autorização: a árvore de trabalho já tem alterações locais do usuário. Pode trabalhar sobre elas; NÃO toque, reverta nem formate nada fora de Files. Não troque de branch, não faça commit.

Files (só estes podem mudar):
- Assets/Art/Models/Vilarejo/Materiais/Agua_Rio_Vilarejo.mat
- Assets/Art/Models/Vilarejo/Materiais/Rio_Riacho.asset
Nenhuma cena, prefab ou script muda. Não salve a cena.

Faça pela Unity (unityMCP, execute_code). O Editor está em Play Mode com o usuário: NÃO saia do Play Mode e não mexa em objetos da cena, seleção ou câmera. Só você usa o Editor agora.
1) Material Agua_Rio_Vilarejo.mat: _IntersectionLength de 1.48 para 0.3. Nenhuma outra propriedade.
2) Malha Rio_Riacho.asset (2107 vértices; bounds locais x -150..150, y 0, z 68.3..75.7): alargar só no eixo z, em torno de z = 72.0:
   z_novo = 72.0 + (z - 72.0) * (10.4 / 7.4)   -> faixa final 66.8..77.2
   Mantenha x, y, UVs, normais, triângulos e contagem de vértices. Use GetVertices/SetVertices e RecalculateBounds() (não recalcule normais).
3) EditorUtility.SetDirty nos dois; AssetDatabase.SaveAssetIfDirty em cada um (não use SaveAssets global: há outros assets sujos do usuário).
4) Captura: renderize Camera.allCameras[0] num RenderTexture 960x540 e grave PNG em UIReview/Visual/agua/depois.png.

Done when (retorne estes números no fim da resposta):
- _IntersectionLength lido do asset = 0.3
- Malha: vertexCount = 2107; bounds z min/max = 66.8 / 77.2 (±0,01); bounds x = -150..150
- git status --short: mudança só em Agua_Rio_Vilarejo.mat e Rio_Riacho.asset além do que já estava modificado
- read_console sem erros novos
