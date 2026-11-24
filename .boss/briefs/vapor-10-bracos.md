Goal: fumaça da Caldeira da Ordem sumindo aos poucos ao longo da subida, com braços/tufos e balanço lateral (valores já testados pelo Claude numa cópia em memória).

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporVolumetrico.shader
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (SÓ pela Unity, via execute_code)

## Shader (VaporDensity; três mudanças exatas, o resto fica igual)
1. Balanço lateral: logo DEPOIS da linha
   `p.xz += float2(sin(h * 6.0 - t * 1.3), cos(h * 5.0 - t * 1.1)) * _Wobble * h * bend;`
   inserir:
   float swayCoord = h * _SwayFreq - t * _SwaySpeed;
   float2 sway = float2(
       SAMPLE_TEXTURE2D_LOD(_DistortTex, sampler_DistortTex, float2(swayCoord, 0.17), 0).r,
       SAMPLE_TEXTURE2D_LOD(_DistortTex, sampler_DistortTex, float2(0.63, swayCoord), 0).r) - 0.5;
   p.xz += sway * _Sway * h * bend;
2. Fade do topo com curva: trocar
   `float topMask = 1.0 - smoothstep(min(_TopFade, 0.9999), 1.0, h);`
   por
   `float topMask = pow(saturate(1.0 - smoothstep(min(_TopFade, 0.9999), 1.0, h)), _TopFadePower);`
3. Erosão pela altura (gera os braços): logo DEPOIS da linha
   `v -= (1.0 - capZoneT) * _CapZoneErode;`
   inserir:
   `v -= smoothstep(_HeightErodeStart, 1.0, h) * _HeightErode;`
Novas Properties (Header "Subida") e no CBUFFER UnityPerMaterial, com defaults:
_Sway 0.2, _SwayFreq 0.8, _SwaySpeed 0.3, _TopFadePower 2.2, _HeightErode 0.8, _HeightErodeStart Range(0,1) 0.15.
Não use palavras reservadas HLSL como nome.

## Material Caldeira_Vapor_Volume.mat (valores finais)
_Sway 0.2, _SwayFreq 0.8, _SwaySpeed 0.3, _TopFadePower 2.2, _HeightErode 0.8, _HeightErodeStart 0.15, _TopFade 0.1, _RadiusTop 0.45, _NoiseAmount 1.15, _TopThin 0.7. Não altere outros valores.

## Prefab
"Vapor Volumetrico" (filho de Caldeira_Fumaca_Chamine): escala local (1.2, 1.5, 1.2) e posição local (0, 0.75, 0) — a base continua exatamente na boca. Nada mais muda no prefab.

Unity (unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): Refresh/ImportAsset ForceUpdate; ShaderUtil.ShaderHasError == false e GetShaderMessages sem erro; conferir os valores no material e a escala/posição no prefab. Não abra nem salve cenas.

Done when: shader compila; valores conferidos; git status sem mudanças fora da lista.
