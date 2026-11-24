Goal: deixar a fumaça rala e "roída" na altura do chapéu da chaminé (o chapéu aparece por entre os fiapos) e gravar a calibração nova.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporVolumetrico.shader
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat

Shader, dentro de VaporDensity (mudança exata, já testada pelo Claude):
1. Logo ANTES da linha `float edge = smoothstep(_Cutoff, _Cutoff + max(_Softness, 1e-4), v);` inserir:
   float capZoneT = smoothstep(_CapTipHeight, _RingMergeEnd, ym);
   v -= (1.0 - capZoneT) * _CapZoneErode;
2. No `return edge * capMask * ...` final, multiplicar também por lerp(_CapZoneDensity, 1.0, capZoneT).
3. Novas Properties no Header "Chapeu" (e no CBUFFER UnityPerMaterial): _CapZoneDensity Range(0,1) = 0.12, _CapZoneErode Range(0,1) = 0.3.
Nada mais muda no shader.

Material (YAML ou pela Unity), valores finais:
_CapZoneDensity: 0.12
_CapZoneErode: 0.3
_RadiusBottom: 0.035
_RingRadius: 0.16
_MouthRadius: 0.06
_RingMergeStart: 0.08
_RingMergeEnd: 0.4
Não altere outros valores.

Unity (pelo unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): AssetDatabase.Refresh (ou ImportAsset com ForceUpdate nos 2 arquivos); ShaderUtil.ShaderHasError == false e GetShaderMessages sem erro; conferir no Material carregado que os 7 valores acima estão aplicados. Não abra nem salve cenas; não toque no prefab.

Done when: shader compila; os 7 valores conferidos no material; git status sem mudanças fora dos 2 arquivos.
