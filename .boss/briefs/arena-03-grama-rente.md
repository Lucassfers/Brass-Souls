Goal: a grama de runtime volta a crescer em volta do adro/pátio do Portão da Colheita e é cortada só onde há lajes (rente às bordas), sem clareira de terra.

Contexto: árvore de trabalho com alterações locais do usuário; você está autorizado a trabalhar sobre elas. A Unity está fora do Play Mode
(cena aberta: Scene_Main_Menu_01). Use o unityMCP; abra `Assets/Scenes/Scene_World_02.unity` e reabra o menu no fim.
No brief arena-02 o retângulo x ∈ [-30.6, -21.8], z ∈ [138.6, 148.4] (mundo) foi pintado inteiro de Dirt B (camada 1); o usuário não quer
essa clareira: quer grama até a borda das lajes. O splat (texel de 0,78 m) é grosso demais para recortar as lajes, por isso o corte passa a
ser por caixas no gerador.

Files (só estes):
- `Assets/Tools/GrassTool MinionsART/GrassRuntimeGen.cs`
- `Assets/Scenes/Scene_World_02.unity`
- `Assets/Scenes/Scene_World_02/Terrain_Vila_Steampunk.asset` (só alphamap)
- temporário: `Assets/_TmpBackupTerreno.asset` (+ .meta) — criar, ler e APAGAR no mesmo passo.

1. Código (`GrassRuntimeGen.cs`), mudança pequena no estilo dos trechos "BRASS SOULS" do arquivo:
   - Campo `[SerializeField] Transform[] areasSemGrama;` com comentário: caixas (posição/rotação/escala do Transform = caixa de 1 m escalada)
     onde a grama de runtime não nasce, ex.: lajes do portão da arena.
   - Função estática pequena que diz se um ponto está dentro de alguma área (`InverseTransformPoint`, |x|,|y|,|z| <= 0,5; ignora nulos).
   - Nos DOIS laços de geração (malha e terreno), junto do teste do `paintBlockMask`, marque `valid = false` se o ponto estiver numa área.
     Não consuma `Random` nesse teste (a semente fixa tem de continuar reproduzindo a mesma grama nos clientes).
   - `OnDrawGizmosSelected` desenhando cada área em wire cube (Gizmos.matrix = transform da área).
   - Compile e confira o Console sem erros.
2. Cena: crie um GameObject vazio `Áreas Sem Grama` como filho de `Grass System - Holder`, com três filhos vazios (rotação identidade,
   valores em mundo), e ligue os três em `areasSemGrama` do GrassRuntimeGen:
   - `Sem Grama - Pátio e Túnel`: centro (-26.22, 0.5, 144.12), escala (8.06, 3, 7.26)
   - `Sem Grama - Adro 8 Lajes`: centro (-26.22, 0.5, 140.23), escala (6.50, 3, 1.04)
   - `Sem Grama - Adro 6 Lajes`: centro (-26.22, 0.5, 139.45), escala (4.94, 3, 1.04)
   Confira pela malha do portão (`SM_Arena_Portao_Grande`, vértices de piso com y local < 0,1 e z de mundo entre 139 e 147,6): todo vértice de
   laje fica dentro de alguma caixa e a folga entre a borda das lajes e a borda da caixa é ≤ 0,2 m. Se não fechar, ajuste as caixas e relate.
3. Splat: devolva ao estado anterior o retângulo pintado no arena-02, mantendo a estrada nova.
   - Copie `UIReview/Backup/Terrain_Vila_Steampunk_antes_arena.asset` para `Assets/_TmpBackupTerreno.asset`, importe, carregue como TerrainData,
     leia o alphamap do retângulo, e APAGUE o temporário com AssetDatabase.DeleteAsset (confirme que o arquivo e o .meta sumiram).
   - Linha central NOVA da estrada = segmentos das retas (pivô -> pivô - 4*forward) de P1 (-15.90,126.39), P2 (-18.73,129.21), P3 (-21.56,132.04)
     + arco da `SM_Estrada_Curva45_Destruida` em (-26.14,139.11) (R = 6 m, sai em +Z).
   - Para cada texel com centro no retângulo x ∈ [-30.6, -21.8], z ∈ [138.6, 148.4]:
     - a até 2,0 m da linha central nova: mantém (Dirt B da estrada);
     - senão, se no backup o texel tinha Dirt B > 0,25 (era a faixa da estrada antiga): copie os pesos do texel de grama pura
       (Dirt B < 0,05 e Dirt A < 0,05) mais próximo fora da faixa nova (busca até 8 texels; sem candidato, Grass A = 1);
     - senão: pesos do backup.
   - Relate quantos texels mudaram e imprima mapa ASCII (# = Dirt B > 0,5, d = Dirt A > 0,5, . = grama) de x ∈ [-31,-17], z ∈ [126,149].
4. Salve cena e assets, reabra `Scene_Main_Menu_01`, confira `git diff --stat ProjectSettings/` (sem mudanças; se houver, restaure).

Rules: não mexa em mais nada (portão, estrada, outros scripts, prefabs); sem scripts novos no projeto (use execute_code para o trabalho de Editor);
sem commit; Console sem erros novos.
Done when: compila sem erro; 3 caixas ligadas no GrassRuntimeGen e cobrindo as lajes com folga ≤ 0,2 m; mapa ASCII sem terra no retângulo fora da
faixa da estrada; temporário apagado; `git diff -- "Assets/Tools/GrassTool MinionsART/GrassRuntimeGen.cs"` pequeno e só com o descrito.
