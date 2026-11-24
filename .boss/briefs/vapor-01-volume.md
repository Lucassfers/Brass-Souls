Goal: trocar o vapor de partículas da chaminé da Caldeira da Ordem por uma pluma volumétrica (raymarch numa caixa) com visual anime em 2 tons, animada pelo CaldeiraVisual ao ligar/desligar.

AUTORIZAÇÃO: a árvore de trabalho está suja com trabalho do usuário (branch feat/visual-do-mundo). Você está autorizado a trabalhar sobre ela. Não toque em nada fora de "Files". Não faça commit, stash, checkout nem restore.

Files (só estes):
- ArtSource/VFX/RollingClouds/ (criar; copiar para cá, sem alterar, os 3 arquivos de referência de C:/Users/Rick/Downloads: RollingCloudsVolume.shader, RollingCloudsVolume.shadergraph, VolumeClouds.hlsl. Fica FORA de Assets de propósito para a Unity não importar)
- Assets/Art/Environment/Shaders/VaporVolumetrico.shader (criar)
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat (criar, pela Unity)
- Assets/Scripts/Environment/CaldeiraVisual.cs (alterar)
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (alterar SÓ pela Unity, via execute_code)

Referência técnica: ArtSource/VFX/RollingClouds/RollingCloudsVolume.shader (tutorial MinionsArt). Reaproveite dele: rayBoxIntersect na caixa unitária (-0.5..0.5) em object space, clamp da entrada em 0, recorte da saída pelo depth (eyeDepth / cosAngle, volta para object space, projeta no raio), loop [loop] com transmitância (passthrough = exp(-density*stepSize); col += sliceCol*visibility*(1-passthrough); visibility *= passthrough), saída premultiplicada (Blend One OneMinusSrcAlpha), ZWrite Off, ZTest Always, Cull Front, DisableBatching True.

Shader "BrassSouls/Environment/Vapor Volumetrico" — URP 17 em HLSL (NÃO CGPROGRAM/UnityCG):
- Tags RenderPipeline=UniversalPipeline, Queue=Transparent, RenderType=Transparent, DisableBatching=True; Pass LightMode=UniversalForward.
- Includes: Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl, Lighting.hlsl, DeclareDepthTexture.hlsl. Depth: SampleSceneDepth(uv) + LinearEyeDepth(raw, _ZBufferParams); câmera em object space com GetWorldToObjectMatrix()/TransformWorldToObject; GetCameraPositionWS(). Ignorar depth quando eyeDepth >= _ProjectionParams.z * 0.999 (céu). Suportar câmera ortográfica não é necessário.
- Todas as propriedades dentro de CBUFFER_START(UnityPerMaterial) (SRP Batcher). Texturas com TEXTURE2D/SAMPLER e SAMPLE_TEXTURE2D_LOD.
- Jitter: InterleavedGradientNoise(positionCS.xy, 0) (do Core), lerp(0.5, jitter, _StepJitter). Sair do loop (break) quando visibility < 0.01.
- Cuidado: não use "point", "sample", "line" etc. como nome de variável (palavras reservadas HLSL).

Campo de densidade (p = posição em object space; a base da caixa y=-0.5 é a boca da chaminé; h = saturate(p.y + 0.5)):
1. Tempo t = _Time.y. Inclinação de vento: p.xz -= _Lean.xy * h * h. Serpenteio: p.xz += float2(sin(h*6.0 - t*1.3), cos(h*5.0 - t*1.1)) * _Wobble * h.
2. Raio da pluma: r = lerp(_RadiusBottom, _RadiusTop, pow(h, _SpreadPower)) * (1 + _Burst * _BurstRadius). dist = length(p.xz). shape = 1 - saturate(dist / max(r, 1e-4)).
3. Puffs: Worley 3D (vizinhança 3x3x3, hash próprio) na posição de MUNDO q = posWS * _PuffScale + float3(0, -t * _RiseSpeed, 0), com q.xz deslocado pela distorção: d = SAMPLE_TEXTURE2D_LOD(_DistortTex, ..., posWS.xz*_DistortScale + float2(0, -t*_RiseSpeed*0.5)).r; q += (d - 0.5) * _Distort. billow = 1 - saturate(F1) (puffs redondos, estilo couve-flor). Detalhe fino: segunda oitava de Worley com escala 2.3x e peso _DetailWeight, somada antes do corte.
4. Frente subindo: a pluma só existe até a altura _Fill, com frente roída pelo ruído: fillMask = smoothstep(0, 0.12, _Fill * 1.15 - h - (1 - billow) * 0.15). Dissipação no topo: topMask = 1 - smoothstep(_TopFade, 1, h).
5. v = shape * _CoreStrength + (billow - 0.5) * _NoiseAmount. Corte anime (borda nítida): edge = smoothstep(_Cutoff, _Cutoff + _Softness, v). density = edge * fillMask * topMask * _Fade * _Density * (1 + _Burst * _BurstDensity). Se density < 1e-4, continue.
   Fazer isso numa função float VaporDensity(float3 posOS, out float billow) reaproveitável.

Luz anime em 2 tons, por passo com densidade > 0:
- Light mainLight = GetMainLight(); ld = normalize(TransformWorldToObjectDir(mainLight.direction)). Uma amostra extra: dl = VaporDensity(p + ld * _ShadowDistance) (com p sem a inclinação aplicada, ou seja, passe a posição original; a função aplica lean/wobble internamente).
- lit = exp(-dl * _ShadowStrength); toon = smoothstep(_ToonThreshold - _ToonSoftness, _ToonThreshold + _ToonSoftness, lit).
- col = lerp(_ShadowColor.rgb, _LitColor.rgb * mainLight.color, toon).
- Brilho do Éter perto da boca (a caldeira tem Éter ciano): col += _GlowColor.rgb * pow(1 - h, _GlowFalloff) * (1 + _Burst).
- Saída: alpha = saturate(1 - visibility); return float4(col_acumulado, alpha) (o acumulado já é premultiplicado pela regra da transmitância; não multiplique de novo por alpha).

Properties (com [Header]s e defaults):
Raymarch: _StepCount Range(8,96)=40, _StepJitter Range(0,1)=0.6, _Density Float=18
Forma: _RadiusBottom=0.06, _RadiusTop=0.42, _SpreadPower=0.7, _CoreStrength=1.1, _Lean Vector=(0.08,0.03,0,0), _Wobble=0.03, _TopFade Range(0,1)=0.6
Puffs: _PuffScale=3.2, _RiseSpeed=0.55, _DetailWeight Range(0,1)=0.35, _NoiseAmount=0.9, _DistortTex 2D="gray"{}, _DistortScale=0.35, _Distort=0.6
Corte: _Cutoff=0.42, _Softness Range(0,1)=0.06
Cor: _LitColor Color=(0.97,0.98,1,1), _ShadowColor Color=(0.58,0.66,0.8,1), [HDR]_GlowColor=(0.18,0.9,0.95,1)*0.6 (escreva os números), _GlowFalloff=6
Luz: _ShadowDistance=0.12, _ShadowStrength=6, _ToonThreshold Range(0,1)=0.5, _ToonSoftness Range(0,0.5)=0.04
Animação (o script escreve por MaterialPropertyBlock): _Fill Range(0,1)=1, _Burst Range(0,1)=0, _Fade Range(0,1)=1, _BurstRadius=0.6, _BurstDensity=0.8

CaldeiraVisual.cs (mudança pequena, manter todo o resto):
- Novo campo [SerializeField] Renderer vaporVolume; (no Header "Referências"). IDs estáticos para _Fill, _Burst, _Fade. Estado: float vaporFill, vaporBurst, vaporFade; float tempoVapor; bool vaporSubindo.
- Ligar com transição: no mesmo ponto em que hoje dispara vaporChamine em 2,0 s, iniciar a subida: vaporFade = 1, tempoVapor = 0. Por Update: vaporFill = 1 - (1-u)^3 com u = clamp01(tempoVapor/1.4); vaporBurst = exp(-tempoVapor*2.2) (começa em 1 e assenta). Continua no loop ligado (o emTransicao termina em 2,8 s, mas a subida/burst precisa seguir até assentar; não amarre isso ao emTransicao).
- Desligar com transição: vaporFade vai a 0 em 1,5 s (smoothstep); fill fica como está. Instant: lit → fill=1, fade=1, burst=0; apagado → fade=0.
- Renderer habilitado só se vaporFade > 0.001. Aplicar via MaterialPropertyBlock (GetPropertyBlock/SetPropertyBlock no próprio vaporVolume, sem índice de submesh). OnDisable/PararVapor NÃO zeram o volume instantaneamente na transição normal; só o apagar instant.
- vaporChamine e vaporApito continuam funcionando como hoje (podem ser null). Nada de Netcode muda: é visual local.

Unity (pelo unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status, verifique EditorApplication.isCompiling / isPlaying):
1. AssetDatabase.Refresh; esperar compilar; conferir que o shader não tem erro: ShaderUtil.ShaderHasError(shader) == false e ShaderUtil.GetShaderMessages sem erro. Corrigir até compilar.
2. Criar Caldeira_Vapor_Volume.mat com o shader; _DistortTex = Assets/Art/Environment/Textures/Sky/MinionsArt_Distort.png.
3. No prefab (PrefabUtility.LoadPrefabContents / SaveAsPrefabAsset / UnloadPrefabContents): criar filho "Vapor Volumetrico" do Transform "Caldeira_Fumaca_Chamine" (é a boca da chaminé, y≈1,33 no root). MeshFilter = mesh interna do Cube (Resources.GetBuiltinResource<Mesh>("Cube.fbx") ou via GameObject.CreatePrimitive e remover o BoxCollider). MeshRenderer com o material novo, shadowCastingMode Off, receiveShadows false, lightProbeUsage Off. Escala de mundo (1.2, 2.4, 1.2), eixo Y alinhado ao Y do root da caldeira, posicionado para a base da caixa ficar exatamente na boca (centro 1,2 m acima da boca, ajustando pela rotação/escala do pai).
4. Atribuir vaporVolume no CaldeiraVisual do prefab (SerializedObject). Desativar o GameObject "Vapor Chaminé" (SetActive(false), não apagar) — o volume o substitui. "Vapor Apito" fica como está.
5. Não abrir nem salvar cenas.

Done when:
- ShaderUtil.ShaderHasError == false para "BrassSouls/Environment/Vapor Volumetrico"; console sem erros de compilação C#.
- O prefab tem "Vapor Volumetrico" com o material e o CaldeiraVisual.vaporVolume apontando para ele; "Vapor Chaminé" inativo.
- `git status --short` mostra só os arquivos da lista acima como novos/alterados por você.
Relate no fim: arquivos alterados e os valores finais de posição/escala local do "Vapor Volumetrico".
