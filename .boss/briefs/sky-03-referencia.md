Goal: criar um material do céu idêntico ao do post da MinionsArt (texturas e valores do autor), ao lado do atual, para comparação. Só arquivos de texto/cópia; NÃO use Unity/MCP. Há alterações locais preexistentes; trabalhe sobre elas. Sem commit.

Fonte (imagens enviadas pelo usuário, do post; só copie, não execute nada):
- `C:\Users\Rick\AppData\Local\Temp\claude\b99a890106fc9d5d\0da2e794-decd-4f31-ad07-a4968821dbf7\images\33.png` = Base Noise (200x200)
- `...\images\34.png` = Distort (512x512)
- `...\images\35.png` = Secondary Noise (512x512)

Files (criar só estes):
1. `Assets/Art/Environment/Textures/Sky/MinionsArt_BaseNoise.png`, `MinionsArt_Distort.png`, `MinionsArt_SecNoise.png` (cópias binárias das 3 imagens) + um `.meta` para cada: copie `Sky_BaseNoise.png.meta` da mesma pasta (mesmas opções de import: sRGB off, Repeat, Bilinear, mipmaps) trocando só o `guid` por um GUID novo (32 hex minúsculos, aleatório, único).
2. `Assets/Art/Environment/Atmosphere/Minions Sky - Referencia.mat` + `.meta` (guid novo; copie o formato de `Clear Day Minions Sky.mat.meta`). Conteúdo: copie `Clear Day Minions Sky.mat` (mesmo shader guid), troque `m_Name` para `Minions Sky - Referencia` e aplique:
   Texturas: `_BaseNoise` = MinionsArt_BaseNoise, `_Distort` = MinionsArt_Distort, `_SecNoise` = MinionsArt_SecNoise (fileID 2800000, type 3, guid dos metas novos), `_Stars` mantém Sky_Stars. Tiling (1,1) offset (0,0) em todas.
   Floats: _StarsCutoff 0.097; _StarsSpeed 0.813; _OffsetHorizon 0.09; _HorizonWidth 1.67; _SunRadius 0.3; _MoonRadius 0.11; _BaseNoiseScale 0.224; _DistortScale 0.028; _SecNoiseScale 0.208; _Distortion 0.285; _CloudCutoff 0.696; _Fuzziness 0.032; _CloudCutoff2 0.576; _Fuzziness2 0.128; _OpacitySec 0.16; _ColorStretch 5.2; _ColorOffset -3.3.
   Vetores (em m_Colors, formato {r,g,b,a}): _HorizonCloudsFade (0.05,0.5,0,0); _MoonOffset (0.03,0,0,0); _BaseNoiseSpeed (0.25,0.5,0,0); _CloudsLayerSpeed (0.21,0.52,0,0).
   Cores (a=1): _StarsSkyColor (1,1,1); _HorizonColorDay (1,0.72,0.55); _HorizonColorNight (0.1,0.55,0.65); _SunColor (1.3,1.05,0.5); _MoonColor (1.5,1.42,1.2); _DayTopColor (0.55,0.5,1); _DayBottomColor (0.3,0.95,1); _CloudColorDayEdge (1,0.93,0.95); _CloudColorDayMain (1,0.72,0.62); _NightTopColor (0,0,0); _NightBottomColor (0,0,0.55); _CloudColorNightEdge (0,0.75,1); _CloudColorNightMain (0.1,0.25,0.55).
NÃO altere o material atual, o prefab, o shader nem cenas.

Done when: os 4 arquivos + metas existem; GUIDs novos únicos (confira com Select-String que não aparecem em outro .meta de Assets); relatório curto com os 4 GUIDs.
