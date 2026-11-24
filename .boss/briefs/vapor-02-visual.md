Goal: melhorar o sombreamento anime e o custo do shader do vapor volumétrico, já implementado e compilando.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporVolumetrico.shader
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat (só valores novos/ajustados, pela Unity ou editando o YAML)

Problemas vistos na captura (sol de frente, intensidade 1,3):
1. Metade de baixo é um bloco branco estourado, sem separação entre os puffs.
2. No topo surgem "bolhas" redondas escuras isoladas no meio do branco.
3. O tom claro satura porque _LitColor é multiplicado por mainLight.color (já inclui a intensidade).

Mudanças:
A. Cor da luz sem estourar: lightTint = mainLight.color / max(1.0, max(mainLight.color.r, max(mainLight.color.g, mainLight.color.b))).
B. Amostra de sombra em METROS de mundo (a caixa tem escala não uniforme 1,2 x 2,4 x 1,2): ldOS = TransformWorldToObjectDir(mainLight.direction, false) (sem normalizar). Duas amostras: VaporDensity(p + ldOS*_ShadowDistance) + VaporDensity(p + ldOS*_ShadowDistance*2.5); lit = exp(-(d1 + d2) * _ShadowStrength). Novo default _ShadowDistance = 0.08 (metros).
C. Definição dos puffs independente da direção da luz (o "AO de couve-flor"): crevice = 1 - smoothstep(_CreviceLow, _CreviceHigh, billow); lightTerm = lit * (1 - crevice * _CreviceStrength). Defaults: _CreviceLow 0.3, _CreviceHigh 0.6, _CreviceStrength 0.7.
D. Três tons em vez de dois: novo _MidColor (0.82,0.88,0.97,1). t1 = smoothstep(_ToonThreshold - s, _ToonThreshold + s, lightTerm) entre _ShadowColor e _MidColor; t2 = smoothstep(_ToonThreshold2 - s, _ToonThreshold2 + s, lightTerm) entre esse resultado e _LitColor*lightTint (s = max(_ToonSoftness,1e-4)). Defaults: _ToonThreshold 0.28, _ToonThreshold2 0.62.
E. Topo mais ralo e etéreo, base sólida: densidade *= lerp(1, _TopThin, h), _TopThin Range(0,1) = 0.35.
F. Custo: em VaporDensity, antes de qualquer Worley/textura, retornar 0 se shape*_CoreStrength + 0.5*_NoiseAmount < _Cutoff, ou se _Fill*1.15 - h <= 0, ou se _Fade <= 0. Manter o resultado visual idêntico onde há densidade.
G. Manter todo o resto (raymarch, depth, glow do Éter, _Fill/_Burst/_Fade, Properties existentes). Adicione as Properties novas no CBUFFER e nos Headers certos. Não use palavras reservadas HLSL como nome (point, sample, line).

Unity (pelo unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): AssetDatabase.Refresh, conferir ShaderUtil.ShaderHasError == false e ShaderUtil.GetShaderMessages sem erro; garantir que o material tem os defaults novos (SetFloat/SetColor nos valores acima para as propriedades novas e para _ShadowDistance/_ToonThreshold) e salvar com AssetDatabase.SaveAssets. Não abra nem salve cenas; não toque no prefab.

Done when: shader compila sem erro; material com os valores novos; git status só mostra mudança nos 2 arquivos acima (além do que já estava sujo antes).
