Goal: trocar a coluna contínua de vapor da Caldeira da Ordem por baforadas de "maria fumaça": puffs de partículas com shader anime falso-volumétrico que sobem alto e se desfazem, mais o volume raymarch encurtado só na boca da chaminé, pulsando a cada baforada.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporPuff.shader (criar)
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Puff.mat (criar, pela Unity)
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat (só valores listados)
- Assets/Scripts/Environment/CaldeiraVisual.cs
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (SÓ pela Unity, via execute_code)
NÃO altere Assets/Art/Environment/Shaders/VaporVolumetrico.shader.

## 1. Shader "BrassSouls/Environment/Vapor Puff" (URP 17, HLSL, para ParticleSystem)
- Tags RenderPipeline=UniversalPipeline, Queue=Transparent, RenderType=Transparent, IgnoreProjector=True; Pass LightMode=UniversalForward. Blend One OneMinusSrcAlpha (premultiplicado), ZWrite Off, Cull Off.
- Includes: Core.hlsl, Lighting.hlsl, DeclareDepthTexture.hlsl. Propriedades no CBUFFER UnityPerMaterial. Não use palavras reservadas HLSL (point, sample, line) como nome.
- Vertex input: POSITION, COLOR, TEXCOORD0 (float4: xy = uv, z = AgePercent, w = StableRandom.x). O renderer do ParticleSystem vai enviar exatamente esses streams (ver seção 3).
- Varyings: positionCS, color, uv, age, seed, eyeDepth (= -TransformWorldToView(positionWS).z), screen uv para o depth.
- Fragmento (d = uv*2-1; age em 0..1; seed = random*97):
  a) Lóbulos: Worley 2D (vizinhança 3x3, hash próprio) em c = d * _LobeScale + seed + float2(0, age * _LobeDrift). Retorne F1 e o vetor do pixel até o ponto mais próximo (lobeVec). lobeBillow = 1 - saturate(F1).
  b) Silhueta: s = (1 - length(d)) + (lobeBillow - 0.5) * _LobeAmount. Corte que sobe com a idade: cut = lerp(_CutStart, _CutEnd, pow(age, _DissolvePower)). mask = smoothstep(cut, cut + _EdgeSoftness, s). Assim o puff nasce redondo, vira lóbulos soltos e some roído, sem desaparecer de repente.
  c) Normal anime "couve-flor": nS = float3(d, sqrt(saturate(1 - dot(d, d)))); nL = float3(-lobeVec * _LobeNormalScale, 1) normalizado; n = normalize(lerp(nS, nL, _LobeNormal)). Espaço de view (câmera olha para -Z, então +Z encara a câmera) para mundo: nWS = normalize(mul((float3x3)UNITY_MATRIX_I_V, n)).
  d) Luz: Light L = GetMainLight(); ndl = dot(nWS, L.direction) * 0.5 + 0.5; crevice = 1 - smoothstep(_CreviceLow, _CreviceHigh, lobeBillow); lightTerm = ndl * (1 - crevice * _CreviceStrength). Três tons com bordas nítidas, igual ao volume: t1 = smoothstep(_ToonThreshold ± _ToonSoftness) entre _ShadowColor e _MidColor; t2 = smoothstep(_ToonThreshold2 ± _ToonSoftness) até _LitColor * lightTint, com lightTint = L.color / max(1, max(L.color.r, max(L.color.g, L.color.b))). Multiplique a cor por color.rgb (vertex color).
  e) Soft particles: soft = saturate((LinearEyeDepth(SampleSceneDepth(screenUV), _ZBufferParams) - eyeDepth) / _SoftDistance). Fade perto da câmera: near = smoothstep(_NearFadeStart, _NearFadeEnd, eyeDepth).
  f) alpha = mask * color.a * soft * near; return float4(col * alpha, alpha). Faça `clip(alpha - 0.002)` para descartar cedo.
- Properties e defaults:
  Lobulos: _LobeScale 2.2, _LobeAmount 0.55, _LobeDrift 0.6, _LobeNormal 0.55, _LobeNormalScale 1.6
  Dissolve: _CutStart 0.12, _CutEnd 0.75, _DissolvePower 1.6, _EdgeSoftness Range(0,0.3) 0.035
  Cor: _LitColor (0.97,0.98,1,1), _MidColor (0.82,0.88,0.97,1), _ShadowColor (0.58,0.66,0.8,1)
  Luz: _ToonThreshold Range(0,1) 0.38, _ToonThreshold2 Range(0,1) 0.62, _ToonSoftness Range(0,0.5) 0.03, _CreviceLow 0.1, _CreviceHigh 0.4, _CreviceStrength 0.35
  Profundidade: _SoftDistance 0.25, _NearFadeStart 0.5, _NearFadeEnd 1.4

## 2. Material Caldeira_Vapor_Puff.mat
Shader acima, defaults acima.

## 3. Prefab (Unity, PrefabUtility.LoadPrefabContents/SaveAsPrefabAsset/UnloadPrefabContents)
a) "Vapor Volumetrico" (filho de Caldeira_Fumaca_Chamine): escala local (1.2, 0.9, 1.2), posição local (0, 0.45, 0), base continua exatamente na boca.
b) Material Caldeira_Vapor_Volume.mat, valores: _RadiusTop 0.3, _TopFade 0.3, _TopThin 0.6, _StepCount 28, _MinSteps 10. Mais nada.
c) Novo filho "Vapor Baforadas" de Caldeira_Fumaca_Chamine, posição local (0, 0.32, 0), rotação local tal que o shape aponte para o +Y do mundo. ParticleSystem:
   - main: duration 1, looping false, playOnAwake false, startLifetime 4.5..6.5, startSpeed 1.4..2.0, startSize 0.45..0.7, startRotation 0..360°, simulationSpace World, gravityModifier -0.04, maxParticles 90, scalingMode Hierarchy.
   - emission: enabled, rateOverTime 0, sem bursts (o script emite).
   - shape: Cone, angle 14, radius 0.08, emitir da base; orientado para cima.
   - velocityOverLifetime: enabled, space World, x 0.35, y 0, z 0.12 (vento).
   - limitVelocityOverLifetime: enabled, limit 0.55, dampen 0.1 (sobe rápido e desacelera, como baforada).
   - sizeOverLifetime: curva 0 -> 0.55, 0.35 -> 1.0, 1 -> 1.7 (suave).
   - rotationOverLifetime: random -20..20 °/s.
   - noise: enabled, strength 0.12, frequency 0.35, scrollSpeed 0.2, quality Medium.
   - colorOverLifetime: alpha 0 em 0, 1 em 0.06, 1 em 1; rgb branco.
   - renderer: Billboard, material Caldeira_Vapor_Puff, sortMode Distance, maxParticleSize 1.2, shadowCastingMode Off, receiveShadows false. SetActiveVertexStreams([Position, Color, UV, AgePercent, StableRandomX]) para TEXCOORD0 = (uv.xy, age, random).
d) CaldeiraVisual: atribuir o campo novo vaporBaforadas = esse ParticleSystem.

## 4. CaldeiraVisual.cs (mudança focada, mantenha o resto)
- Novos campos no Header "Referências"/um Header "Baforadas":
  [SerializeField] ParticleSystem vaporBaforadas;
  [SerializeField] Vector2 intervaloBaforada = new Vector2(0.8f, 1.6f);
  [SerializeField, Range(0f, 1f)] float chancePausa = 0.2f;   // pausa extra de 1,5–3 s
  [SerializeField, Min(1)] int puffsPorBaforada = 3;
  [SerializeField, Range(0f, 1f)] float vaporOcioso = 0.3f;   // volume da boca entre baforadas
- Estado: float proximaBaforada; float tempoPulso = 99f; int baforadasDePartida.
- Baforada(float tamanho): emite puffsPorBaforada partículas com ParticleSystem.EmitParams { applyShapeToPosition = true, startSize = Random.Range(0.45f, 0.7f) * tamanho } (uma chamada Emit(params, 1) por puff, para cada um ter tamanho próprio); zera tempoPulso.
- Partida: no mesmo ponto de 2,0 s onde hoje começa a subida do volume, agendar 3 baforadas de partida (tamanho 1.4) espaçadas 0,3 s; depois disso o ritmo normal: proximaBaforada = relógio + Random.Range(intervalo) + (Random.value < chancePausa ? Random.Range(1.5f, 3f) : 0).
- Ligado sem transição (instant / startLit) já começa no ritmo normal.
- Pulso do volume: pulso = Mathf.Exp(-tempoPulso * 3.5f). No volume: _Burst = max(vaporBurst atual da ignição, pulso); _Fade = vaporFade * Mathf.Lerp(vaporOcioso, 1f, pulso). Mantenha _Fill como está.
- Apagar: para de agendar baforadas; as partículas já emitidas continuam e se desfazem sozinhas (não dar Clear na transição normal). OnDisable e apagar instant podem dar Clear.
- vaporChamine/vaporApito continuam como hoje. Nada de Netcode: é visual local.

Unity (pelo unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling; ShaderUtil.allowAsyncCompilation pode ficar como está):
- Refresh, esperar compilar; ShaderUtil.ShaderHasError == false para o shader novo e GetShaderMessages sem erro; console sem erro C#.
- Não abra nem salve cenas.

Done when: shader compila; prefab com "Vapor Baforadas" configurado e ligado ao CaldeiraVisual; volume com escala (1.2, 0.9, 1.2) e posição (0, 0.45, 0); git status sem mudanças fora da lista. Relate os valores finais.
