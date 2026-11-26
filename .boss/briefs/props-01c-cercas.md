# props-01c — cercas na ladeira acompanham o terreno (Scene_World_02)

Mesmas regras de `.boss/briefs/props-01-chao.md` (leia: branch, só `execute_code`, C# 6, sair do Play, nada de scripts novos).
NÃO chame `AssetDatabase.Refresh`/reimport e não mexa em `Assets/Art/Models/` (outro agente está regenerando FBX em paralelo).

## Problema
4 instâncias de `SM_Cerca_Madeira` (filhos de `Mapa Novo/Vila Steampunk/Vila (spawn)`) são retas e horizontais numa ladeira: uma
ponta flutua e a outra enterra até 0.86 m (medido pelo Claude; terreno nas duas pontas):
- (-26.80, -0.05, -6.00) rot (0,0,0): terreno 0.16 / 0.00
- (19.00, 0.06, 24.00) rot (0,90,0): terreno 0.03 / 0.28
- (19.00, 0.31, 27.10) rot (0,90,0): terreno 0.30 / 1.17
- (19.00, 1.71, 30.20) rot (0,90,0): terreno 1.20 / 1.76 (ponta baixa 0.51 no ar)

## Fazer
Para cada uma: ache os 2 mourões das pontas pelos vértices do mesh (extremos ao longo do comprimento), meça a altura do terreno
(`Terrain.SampleHeight`) no centro de cada mourão, incline o segmento em torno do eixo horizontal perpendicular ao comprimento para
que a linha mourão-a-mourão acompanhe o terreno, e ajuste `y` para que a base de CADA mourão fique 0.03 m abaixo do terreno
(vértice mais baixo de cada mourão). Mantenha X/Z do centro e a rotação em Y. `Undo.RecordObject`, salve a cena.

## Files
`Assets/Scenes/Scene_World_02.unity`. Mais nada.

## Done when
1. Tabela: cerca, rotação antes -> depois, y antes -> depois, folga da base de cada mourão (tem de ficar entre -0.06 e 0.0).
2. Diff da cena só nesses 4 Transforms.
3. Captura `UIReview/Visual/props/cercas_depois.png` de `(14.5,2.2,28.5)` olhando `(19.0,1.0,28.8)` (FOV 55, pós-processamento,
   1280x720; câmera/RT temporárias destruídas). Console sem erros novos; editor fora do Play.
