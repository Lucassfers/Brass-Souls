Goal: corrigir duas sobras do brief arena-02 na Scene_World_02 (terra da estrada antiga ainda pintada; flag static faltando na vegetação da curva nova).

Contexto: árvore de trabalho com alterações locais do usuário; você está autorizado a trabalhar sobre elas. A Unity já está FORA do Play Mode
(cena aberta: Scene_Main_Menu_01, limpa) — abra `Assets/Scenes/Scene_World_02.unity` pelo unityMCP e reabra o menu no fim.

Files (só estes): `Assets/Scenes/Scene_World_02.unity`, `Assets/Scenes/Scene_World_02/Terrain_Vila_Steampunk.asset` (só alphamap).
Backups já existem em `UIReview/Backup/*_antes_arena.*` (não sobrescreva).

1. Splat. Problema: a faixa de Dirt B (camada 1) da estrada antiga (yaw 147) era mais larga que 1,6 m; ao devolver grama você copiou pesos de
   vizinhos que ainda eram terra, então sobrou uma faixa de ~2–3 m de terra a leste do traçado novo (z 128–141).
   Correção, só em texels com centro dentro de x ∈ [-27.5, -17], z ∈ [126, 142] (mundo):
   - Linha central NOVA = segmentos das retas (pivô -> pivô - 4*forward) da peça de referência (-13.07,123.56), P1 (-15.90,126.39),
     P2 (-18.73,129.21), P3 (-21.56,132.04) + linha central da Curva45 em (-26.14,139.11) (amostre a malha ou o arco R = 6 m).
   - Mantenha: texels a até 2,0 m da linha central nova e texels dentro do retângulo x ∈ [-30.6, -21.8], z ∈ [138.6, 148.4].
   - Demais texels com Dirt B > 0,25: copie os pesos do texel mais próximo que seja grama pura (Dirt B < 0,05 e Dirt A < 0,05) e esteja fora
     das áreas mantidas (busca até 8 texels); sem candidato, Grass A = 1.
   - Relate quantos texels mudaram e imprima um mapa ASCII (# = Dirt B > 0,5, . = grama) de x ∈ [-31,-17], z ∈ [126,149] antes e depois.
2. Na instância nova `SM_Estrada_Curva45_Destruida` (pivô (-26.14,*,139.11)), aplique ao filho `SM_Estrada_Curva45_Destruida_Vegetacao` as mesmas
   StaticEditorFlags que o filho de vegetação de P3 usa (as retas têm 87 no raiz e no filho).
3. Salve cena e assets, reabra `Scene_Main_Menu_01`, confira `git diff --stat ProjectSettings/` (sem mudanças; se houver, restaure).

Rules: não mexa em mais nada; sem scripts novos no projeto (use execute_code); sem commit; Console sem erros novos.
Done when: mapa ASCII "depois" sem terra a mais de ~2 m da linha central nova (fora do retângulo do adro) e o filho de vegetação com flags iguais às de P3.
