Goal: (1) cortar o custo do vapor volumétrico com a câmera perto; (2) fazer a fumaça sair por baixo do chapéu da chaminé e contorná-lo, em vez de atravessá-lo.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporVolumetrico.shader
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat (só adicionar/ajustar as propriedades novas abaixo)

Contexto: a caixa do volume tem escala local (1.2, 2.4, 1.2) e a base (posOS.y = -0.5) fica exatamente na boca da chaminé. Medido no mesh, em METROS relativos à boca (eixo da chaminé = eixo da caixa): a aba do chapéu está em y = 0.055 com raio 0.145; o chapéu é um cone que vai da aba até a ponta em y = 0.135 (raio 0). Entre a boca (y=0) e a aba existe uma fresta de 5,5 cm por onde a fumaça deve sair. Medição atual: câmera a ~1,3 m, 1080p, o vapor custa ~16,6 ms por quadro. Meta: < 4 ms no mesmo enquadramento, sem perder o visual de longe.

PARTE 1 — custo:
A. Tamanho da caixa em metros: boxSize = float3(length(UNITY_MATRIX_M._m00_m10_m20), length(UNITY_MATRIX_M._m01_m11_m21), length(UNITY_MATRIX_M._m02_m12_m22)) (ou GetObjectToWorldMatrix()). Use-o onde precisar converter metros <-> object space.
B. Passos adaptativos: camDist = distância em mundo da câmera ao centro do objeto (TransformObjectToWorld(0)). stepCount = clamp(round(_StepCount * saturate(camDist / _FullQualityDistance)), _MinSteps, _StepCount). Novas props: _MinSteps Range(4,64) = 14, _FullQualityDistance Float = 5.
C. Fade perto da câmera (também evita a fumaça tapar o jogador): em metros de mundo, _NearFadeStart = 0.6, _NearFadeEnd = 1.8. O raio começa em max(entry, nearStartOS), onde nearStartOS = _NearFadeStart / length(TransformObjectToWorldDir(rayDirection, false)) (rayDirection é normalizado em OS). Densidade de cada amostra *= smoothstep(_NearFadeStart, _NearFadeEnd, distância em mundo da câmera até a amostra). Se entry >= exit depois disso, retorna 0.
D. Amostras de sombra baratas: VaporDensity ganha um parâmetro bool detail. As 2 amostras de sombra usam detail=false: pulam a 2ª oitava de Worley e a textura de distorção (billow só da 1ª oitava, sem distorção). A amostra principal usa detail=true. Se a densidade da amostra principal * stepSize < 0.002, pule o cálculo de luz dessa amostra (contribuição invisível).
E. Mantenha o early-out que já existe e o break por visibility < 0.01.

PARTE 2 — chapéu (tudo em metros, relativo à boca; pm = posOS * boxSize; ym = (posOS.y + 0.5) * boxSize.y; rm = distância radial em metros ao eixo, calculada DEPOIS da inclinação/serpenteio, mas com inclinação/serpenteio multiplicados por smoothstep(0.1, 0.45, ym) para não deslocar a fumaça na altura do chapéu):
F. Linha central da fumaça vira um anel que fecha numa coluna: ringR(ym) = lerp(_MouthRadius, _RingRadius, smoothstep(0, _CapBrimHeight, ym)) * (1 - smoothstep(_RingMergeStart, _RingMergeEnd, ym)). Largura da pluma em metros: width = raio atual da coluna (o lerp _RadiusBottom/_RadiusTop com pow e burst, que hoje está em OS) * boxSize.x. shape = 1 - saturate(abs(rm - ringR) / max(width, 1e-4)). Ou seja: perto da boca a fumaça sai em leque pela fresta, sobe como uma "manga" em volta do chapéu e, acima da ponta, converge para a coluna atual. Durante o burst, o anel abre mais: ringR *= 1 + _Burst * 0.35.
G. Recorte do chapéu sólido: dentro do cone (ym entre _CapBrimHeight e _CapTipHeight e rm < _CapRadius * (1 - (ym - _CapBrimHeight) / (_CapTipHeight - _CapBrimHeight)) + 0.01) a densidade é 0, com transição suave de ~1,5 cm (smoothstep sobre a distância assinada ao cone). Aplicar o recorte nas três chamadas de densidade (as de sombra incluídas, para a aba fazer sombra coerente).
H. O early-out de forma (shape*_CoreStrength + 0.5*_NoiseAmount < _Cutoff) continua válido com o novo shape.
Novas props (Header "Chapéu", metros): _MouthRadius 0.07, _RingRadius 0.17, _CapBrimHeight 0.055, _CapTipHeight 0.135, _CapRadius 0.145, _RingMergeStart 0.12, _RingMergeEnd 0.42.

Regras: tudo no CBUFFER UnityPerMaterial; não use palavras reservadas HLSL como nome (point, sample, line); mantenha o resto do shader (raymarch, depth, 3 tons, crevice, glow, _Fill/_Burst/_Fade).

Unity (pelo unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): AssetDatabase.Refresh; ShaderUtil.ShaderHasError == false e GetShaderMessages sem erro; gravar no material os defaults das props novas (SetFloat) e AssetDatabase.SaveAssets. Não abra nem salve cenas; não toque no prefab.

Done when: shader compila; material com as props novas; git status sem mudanças fora dos 2 arquivos. Não precisa medir nem capturar imagem (o Claude faz).
