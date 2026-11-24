Goal: aplicar no Brass Souls o skybox estilizado da MinionsArt (shader `Assets/SkyboxUpdateUnity6.shader`, baixado pelo usuário) como céu do clima "Clear Day", usado em Scene_World_01 e Scene_World_02.

Autorização: a árvore de trabalho tem alterações locais preexistentes (.boss/, ArtSource/FogWall/*.blend1). Pode trabalhar sobre elas; não toque nelas. Não troque de branch, não faça commit.

Contexto:
- URP 17 (Unity 6). O céu atual é `Assets/Art/Environment/Atmosphere/Clear Day Sky.mat` (shader `BrassSouls/Environment/Stylized Sky`), aplicado pelo componente `WorldAtmosphere` (Assets/Scripts/Environment/WorldAtmosphere.cs, campo `skybox`) que está no prefab `Assets/Prefabs/Environment/Atmosphere - Clear Day.prefab`.
- Direção de arte: mundo diurno colorido, anime, sem dominante laranja. Cor do horizonte do céu = cor da névoa (0.70, 0.82, 0.94).
- O shader usa `_WorldSpaceLightPos0` (RenderSettings.sun) para sol, lua e dia/noite.

Files (só estes):
1. Mover `Assets/SkyboxUpdateUnity6.shader` para `Assets/Art/Environment/Shaders/MinionsSky.shader` usando `AssetDatabase.MoveAsset` pelo unityMCP (preserva o GUID/meta). Edições no shader:
   - renomear para `Shader "BrassSouls/Environment/Minions Sky"`;
   - remover a declaração duplicada de `_SecNoiseScale` no bloco Properties (a segunda, em "Secondary Cloud Settings");
   - Tags: `"Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox"`, e `Cull Off ZWrite Off` no Pass;
   - nuvens não podem aparecer abaixo do horizonte (hoje `skyUV` espelha): multiplicar `cloudsLerp` por `saturate(i.uv.y * 20)`;
   - manter o resto da lógica igual (comentário de 1 linha no topo: "Base: skybox estilizado da MinionsArt (Patreon), adaptado").
2. Criar `Assets/Art/Environment/Textures/generate_sky_textures.py` (numpy + PIL, sem outras libs; seguir o estilo de generate_environment_textures.py na mesma pasta) gerando, em `Assets/Art/Environment/Textures/Sky/`:
   - `Sky_BaseNoise.png` 512x512, fBm de value/perlin noise TILEÁVEL (periódico), 4 oitavas;
   - `Sky_CloudNoise.png` 512x512, fBm tileável com formas maiores e mais "fofas" (para recortes de nuvem anime), 5 oitavas, contraste normalizado 0..1;
   - `Sky_SecNoise.png` 512x512, worley/cellular invertido tileável, suavizado;
   - `Sky_Stars.png` 1024x1024, fundo preto com ~1500 pontos brancos de 1-2 px de brilho variado.
   Seed fixa. Rodar o script. Import (via unityMCP/TextureImporter): sRGB desligado nas três noises, Wrap Repeat, filtro Bilinear, mipmaps ligados; estrelas: Point, Repeat, sem compressão.
3. Criar `Assets/Art/Environment/Atmosphere/Clear Day Minions Sky.mat` com o shader novo e as texturas acima (`_BaseNoise`=Sky_BaseNoise, `_Distort`=Sky_CloudNoise, `_SecNoise`=Sky_SecNoise, `_Stars`=Sky_Stars). Valores iniciais:
   - DayTop (0.16,0.42,0.86), DayBottom (0.70,0.82,0.94), HorizonColorDay (0.70,0.82,0.94), HorizonWidth 4, OffsetHorizon 0;
   - Sun (1,0.95,0.82) intensidade HDR ~3, SunRadius 0.08; Moon (0.85,0.9,1) x2, MoonRadius 0.12;
   - nuvens dia: Edge (1,1,1), Main (0.78,0.85,0.95); CloudCutoff 0.5, Fuzziness 0.04, CloudCutoff2 0.55, Fuzziness2 0.2, OpacitySec 0.4; ColorStretch 2, ColorOffset -0.6; escalas Base 0.08, Distort 0.05, Sec 0.04, Distortion 0.3; velocidades pequenas (BaseNoiseSpeed (0.4,0.2), CloudsLayerSpeed (0.3,0.1)); HorizonCloudsFade (0, 0.3);
   - noite: Top (0.02,0.03,0.10), Bottom (0.08,0.12,0.28), HorizonNight (0.15,0.22,0.40), nuvens noite Edge (0.45,0.6,0.9) Main (0.12,0.18,0.35), StarsSkyColor (1,1,1), StarsCutoff 0.5, StarsSpeed 0.3.
   Ajuste esses valores olhando a captura até as nuvens ficarem nítidas, brancas, com recorte de anime e cobertura moderada (~35-45% do céu), sem padrão de repetição visível.
4. `Assets/Prefabs/Environment/Atmosphere - Clear Day.prefab`: trocar só o campo `skybox` do WorldAtmosphere para o material novo. NÃO apagar `Clear Day Sky.mat` nem o shader antigo (rollback).

Rules: não alterar cenas além do que o WorldAtmosphere aplica; não instalar pacotes; não alterar ProjectSettings (se rodar algo que suje `ProjectSettings/EditorSettings.asset`, restaure). Só um agente no Editor.

Done when:
- Console da Unity sem erros de compilação do shader (`read_console`).
- Capturas antes/depois em `UIReview/Visual/sky_before.png` e `sky_after.png` (+ `sky_after_up.png` olhando ~40° para cima) da Scene_World_02: câmera temporária com `renderPostProcessing`, render em RenderTexture, gravar PNG, apagar a câmera depois. Abra a cena Scene_World_02 sem salvá-la com alterações.
- `git status` mostra apenas: shader movido, script + PNGs/metas de Sky/, material novo, prefab Clear Day alterado.
