Goal: trocar a mancha única e borrada da grama por manchas em 3 faixas de verde (escura / média / clara) com borda toon, como num chão pintado de anime.

Files: Assets/Art/Environment/Shaders/GrassLit.shader (só este arquivo; não mexer no .mat, no compute, nem nos scripts).

Contexto: a árvore de trabalho já tem centenas de alterações locais do usuário em outros arquivos. Você está autorizado a trabalhar com elas presentes; não toque, não reverta e não faça stage de nada além do arquivo acima. Não rode git add/commit.

Interface (pass ForwardLit apenas; ShadowCaster e DepthOnly ficam como estão):

1. Properties: remover `_PatchColor` e substituir o bloco "Controles das manchas de cor em escala de mundo" por:
   _PatchDarkTint ("Manchas escuras (multiplica a cor)", Color) = (0.55, 0.78, 0.72, 1)
   [HDR] _PatchLightTint ("Manchas claras (multiplica a cor)", Color) = (1.1, 1.06, 0.82, 1)
   _PatchStrength ("Força das manchas", Range(0, 1)) = 1
   _PatchScale ("Frequência das manchas por metro", Range(0.02, 0.5)) = 0.12
   _PatchWarp ("Distorção das manchas", Range(0, 3)) = 1.2
   _PatchDarkThreshold ("Limiar das manchas escuras", Range(0, 1)) = 0.42
   _PatchLightThreshold ("Limiar das manchas claras", Range(0, 1)) = 0.6
   _PatchEdge ("Suavidade da borda das manchas", Range(0.001, 0.2)) = 0.03
   Mesmos nomes no CBUFFER UnityPerMaterial (half4 para cores, half para o resto, float para _PatchScale); remover `_PatchColor` dele.

2. Manter `GrassPatchNoise(float2)` como está. Adicionar logo abaixo:
   float GrassPatchField(float2 worldXZ)
   {
       float2 p = worldXZ * _PatchScale;
       float2 warp = float2(GrassPatchNoise(p + float2(17.3, 5.1)), GrassPatchNoise(p + float2(41.7, 23.9))) - 0.5;
       p += warp * _PatchWarp;
       return GrassPatchNoise(p) * 0.65 + GrassPatchNoise(p * 2.3 + float2(7.1, 3.7)) * 0.35;
   }

3. No Frag, substituir as duas linhas de `patchNoise` (a que calcula e a que faz o lerp com `_PatchColor`) por:
   half patchField = (half)GrassPatchField(input.positionWS.xz);
   half darkMask = 1.0 - smoothstep(_PatchDarkThreshold - _PatchEdge, _PatchDarkThreshold + _PatchEdge, patchField);
   half lightMask = smoothstep(_PatchLightThreshold - _PatchEdge, _PatchLightThreshold + _PatchEdge, patchField);
   half3 patchTint = lerp(half3(1.0, 1.0, 1.0), _PatchDarkTint.rgb, darkMask);
   patchTint = lerp(patchTint, _PatchLightTint.rgb, lightMask);
   albedo *= lerp(half3(1.0, 1.0, 1.0), patchTint, _PatchStrength);
   O resto do Frag (brilho da ponta, oclusão da base, luz, contorno, névoa) fica igual e na mesma ordem.

4. Atualizar os comentários em português afetados ("manchas amplas" -> três faixas com borda toon). Um comentário de uma linha no GrassPatchField explicando a distorção (deixa as manchas orgânicas em vez de quadriculadas).

Rules: HLSL do URP; não usar palavras reservadas de HLSL como nome de variável (ex.: `point`, `line`, `sample`); comentários em português com acentos; nada de include novo; nada de keyword nova.

Done when (rodar no PowerShell na raiz do projeto):
  Select-String -Path Assets/Art/Environment/Shaders/GrassLit.shader -Pattern '_PatchColor'          -> nenhuma ocorrência
  (Select-String -Path Assets/Art/Environment/Shaders/GrassLit.shader -Pattern '_PatchDarkTint').Count  -> 3 (Properties, CBUFFER, Frag)
  (Select-String -Path Assets/Art/Environment/Shaders/GrassLit.shader -Pattern 'GrassPatchField').Count -> 2
  git status --short -- Assets/Art/Environment/Shaders/  -> só GrassLit.shader alterado por você
