Goal: na Scene_World_02, a estrada destruída chega reta e centrada no adro do Portão da Colheita (curva de 45°), e a grama deixa de nascer sobre o adro/pátio/túnel.

Contexto: a árvore de trabalho tem muitas alterações locais do usuário; você está autorizado a trabalhar sobre elas (não reverta nada).
O adro do portão já foi acrescentado ao FBX `SM_Arena_Portao_Grande` (brief arena-01): borda da frente em z(mundo) ≈ 139,08.
Use o Editor da Unity pelo unityMCP (você é o único agente nele agora). Se estiver em Play Mode, saia (stop). Se a cena aberta
(Scene_Main_Menu_01) não estiver suja, abra `Assets/Scenes/Scene_World_02.unity`; se estiver suja, PARE e relate.

Files (só estes):
- `Assets/Scenes/Scene_World_02.unity`
- `Assets/Scenes/Scene_World_02/Terrain_Vila_Steampunk.asset` (só o alphamap)
- backups em `UIReview/Backup/` e capturas em `UIReview/Visual/` (ignoradas pelo git)

Passos:
-1. Apague `Assets/Art/Models/Vilarejo/Fonte~/Portao_Grande.blend1` (sobra do save do Blender no brief anterior). Rode AssetDatabase.Refresh para
   a Unity importar o `SM_Arena_Portao_Grande.fbx` regenerado e confirme que a malha principal tem z mínimo (mundo) ≈ 139,07 na cena.
0. Backups: copie a cena e o terreno para `UIReview/Backup/Scene_World_02_antes_arena.unity` e `UIReview/Backup/Terrain_Vila_Steampunk_antes_arena.asset`.
1. Estrada (instâncias de FBX na cena; ache pelo nome + posição do pivô, tolerância 0,1 m):
   - Referência: `SM_Estrada_Reta_Destruida` em (-13.07, *, 123.56) (yaw 135, forward ≈ (0.71,0,-0.71)). Cada reta tem 4 m e vai do pivô até pivô - 4*forward.
   - P1 `SM_Estrada_Reta_Cobre_Destruida` (-15.90, *, 126.39): mantém posição, rotação = a da referência.
   - P2 `SM_Estrada_Reta_Destruida` (-18.05, *, 129.76): posição = P1 - 4*fwd; rotação = a da referência.
   - P3 `SM_Estrada_Reta_Cobre_Destruida` (-20.20, *, 133.13): posição = P2 - 4*fwd; rotação = a da referência.
   - E = P3 - 4*fwd (fim da reta, ≈ (-24.38, *, 134.87)).
   - Nova instância de `Assets/Art/Models/Vilarejo/Estrada/SM_Estrada_Curva45_Destruida.fbx` (PrefabUtility.InstantiatePrefab), rotação identidade (yaw 0),
     posição = E - (1.7574, 0, -4.2426) ≈ (-26.14, *, 139.12). Nesse giro a peça recebe a estrada vinda de noroeste e sai apontando para +Z.
     CONFIRME pela malha: a extremidade de entrada da curva tem de coincidir com a borda final de P3 (erro < 3 cm) e a saída (z local 0) ficar em z ≈ 139,1.
     Mesmo pai, layer, tag e flags de static de P3; se P3 tiver componentes acrescentados na instância (ex.: MeshCollider), replique no novo.
   - Apague a instância `SM_Estrada_Reta_Destruida` em (-22.36, *, 136.50) e a `SM_Estrada_Fim_Destruida` em (-24.51, *, 139.87).
   - y de cada pivô = altura do terreno no pivô (Terrain.SampleHeight + posição y do terreno).
   - Relate a folga/sobreposição entre a saída da curva (z) e a borda da frente do adro (z mínimo da malha do portão perto de x = -26,2).
2. Splat do terreno (alphamap 512x512; camadas 0 Grass A, 1 Dirt B, 2 Grass B, 3 Dirt A; Dirt B bloqueia a grama de runtime).
   Mexa SÓ em texels dentro de x ∈ [-36, -8], z ∈ [118, 152] (mundo):
   - Meça antes como a estrada existente está pintada: amostre o alphamap atravessando a peça de referência (-13.07,123.56) na perpendicular e relate
     a meia-largura da faixa de Dirt B e se a borda é dura ou misturada. Use a mesma meia-largura e o mesmo tipo de borda nas faixas novas.
   - Pegada NOVA = faixas das retas P1..P3 (posições novas) + arco da curva (amostre a linha central da malha) + retângulo do adro/pátio/túnel
     x ∈ [-30.6, -21.8], z ∈ [138.6, 148.4].
   - Pegada VELHA = faixas das peças antigas (pivôs antigos, yaw 147): P2 antigo, P3 antigo, a reta apagada e a peça Fim (2 m).
   - Texels na nova: Dirt B (igual à estrada existente). Texels só na velha: grama de volta, copiando os pesos do texel mais próximo fora das duas pegadas
     (raio até 6 texels; se não houver, Grass A = 1).
   - Relate quantos texels viraram terra e quantos voltaram a grama.
3. Salve a cena e os assets. Reabra a `Scene_Main_Menu_01` no fim.
4. Captura DEPOIS (câmera temporária com renderPostProcessing, RenderTexture -> PNG, câmera destruída no fim; com a World_02 aberta, antes de reabrir o menu):
   topo ortográfico (pos (-24,60,136), olhando para baixo, size 11) -> `UIReview/Visual/arena02_depois_topo.png`;
   perspectiva (pos (-21.5,6,128) olhando para (-26,0.5,143), fov 55) -> `UIReview/Visual/arena02_depois_persp.png`.
   Sem Play Mode a grama de runtime não aparece; tudo bem.
5. Confira `git diff --stat ProjectSettings/`: se `EditorSettings.asset` mudou (m_EnterPlayModeOptions), restaure o valor original.

Rules: não mexa no portão nem em outro objeto/arquivo; não crie scripts no projeto (use execute_code); sem commit; Console sem erros novos.

Done when: relatório com posições finais das 3 retas e da curva, erro de encaixe P3->curva, folga curva->adro, meia-largura medida, contagem de texels, capturas gravadas.
