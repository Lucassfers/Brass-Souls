Goal: anéis de ondulação na água do Stylized Water 3 (SW3) em volta de player e inimigos que estejam dentro dela — a parte "ripples" do tutorial "Shader Graph Interactive Water", sem câmera extra, sem layer nova e sem particle system.

## Contexto (leia antes)
Projeto Unity 6000.0.70f1, URP 17.3, Netcode for GameObjects. Branch atual `feat/otimizacao-de-desempenho` — NÃO troque de branch.
O working tree tem ~360 alterações sem commit de outras tarefas (grama, vilarejo, luz, otimização), inclusive em
`Assets/Scenes/Scene_World_02.unity`, prefabs e `.boss/`. São CONHECIDAS e AUTORIZADAS: preserve, não altere, não pare por causa delas.
Rio: GameObject `Rio (Stylized Water)` (filho de `Atmosfera e Agua`) na Scene_World_02: malha plana `Rio_Riacho` em y = -0.95,
material `Assets/Art/Models/Vilarejo/Materiais/Agua_Rio_Vilarejo.mat` (SW3, keywords `_RIVER`, `_INTERSECTION_FOAM`, sem surface foam).
Todo objeto de água SW3 tem o componente `StylizedWater3.WaterObject` (lista estática `WaterObject.Instances`, campos `meshFilter`, `meshRenderer`).
Personagens (player, inimigos, bosses) herdam de `CharacterManager` (NetworkBehaviour; `isDead` é `NetworkVariable<bool>`).

## Files (só esses)
- novo `Assets/Art/Environment/Shaders/WaterRipples.hlsl`
- novo `Assets/Art/Environment/Shaders/WaterRippleStamp.shader`
- novo `Assets/Art/Environment/Water/Ripple_Ring.png` (copiar de `C:\Users\Rick\AppData\Local\Temp\claude\b99a890106fc9d5d\a90f02bc-f664-4c07-94bb-4770772889b6\images\52.png`; RGBA opaco, fundo preto e anel branco no RGB)
- novo `Assets/Art/Environment/Water/M_Water_Ripple_Stamp.mat`
- novo `Assets/Scripts/Environment/WaterRippleSystem.cs`
- `Assets/Addons/Stylized Water 3/Shaders/Passes/ForwardPass.hlsl` — SÓ as 2 inserções descritas abaixo
- `Assets/Scenes/Scene_World_02.unity` — SÓ adicionar 1 GameObject
- `.meta` gerados pela Unity para os arquivos novos; capturas em `UIReview/Visual/` (pasta ignorada pelo git)

## Interface

### WaterRipples.hlsl (guard `BRASS_WATER_RIPPLES_INCLUDED`)
Globais fora de CBUFFER: `TEXTURE2D(_BrassRippleRT); SAMPLER(sampler_BrassRippleRT); float4 _BrassRippleArea;`
(`_BrassRippleArea`: xy = centro XZ da área no mundo, z = meia largura em metros, w = corte; z <= 0 significa sistema desligado).
`half BrassWaterRipple(float3 positionWS)`:
- `if (_BrassRippleArea.z <= 0) return 0;` (sem sistema na cena a textura global é a padrão; sem esse retorno o rio inteiro fica branco)
- `uv = (positionWS.xz - _BrassRippleArea.xy) / (2 * _BrassRippleArea.z) + 0.5`
- borda: `d = abs(uv - 0.5); edge = saturate((0.5 - max(d.x, d.y)) * 10)`
- `v = SAMPLE_TEXTURE2D(_BrassRippleRT, sampler_BrassRippleRT, uv).r`
- `return smoothstep(_BrassRippleArea.w, _BrassRippleArea.w + 0.05, v) * edge;` (o smoothstep de corte do tutorial)

### ForwardPass.hlsl (SW3) — duas inserções, cada uma com comentário `// BRASS SOULS: ...`
1. No topo do arquivo, antes da primeira struct: `#include "Assets/Art/Environment/Shaders/WaterRipples.hlsl"`.
2. Dentro do bloco `#if _INTERSECTION_FOAM`, logo depois do `if(positionWS.y < scene.positionWS.y) water.intersection = 0;` + `#endif`
   e antes de `//water.density += water.intersection;`:
   `water.intersection = max(water.intersection, BrassWaterRipple(positionWS));`
   (o anel vira espuma de interseção: branco `_IntersectionColor`, entra no alpha, tira reflexo/especular. Exatamente o look do tutorial.)
Não mexa em mais nada do SW3.

### WaterRippleStamp.shader — `Shader "Hidden/BrassSouls/Water Ripple Stamp"`
Uma Pass, HLSL com `Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl`.
`Blend One One`, `ZWrite Off`, `ZTest Always`, `Cull Off`. Propriedade `_MainTex`.
Vertex: `positionCS = mul(_BrassRippleStampVP, float4(positionOS.xyz, 1))` (matriz global setada pelo C#; NÃO usar UNITY_MATRIX_VP), passa uv e cor de vértice.
Fragment: `v = SAMPLE_TEXTURE2D(_MainTex, ...).r * color.a; return half4(v, v, v, v);`

### Ripple_Ring.png (TextureImporter)
sRGB desligado, wrap Clamp, mipmaps ligados, sem compressão, alphaSource None.

### M_Water_Ripple_Stamp.mat
Shader acima, `_MainTex` = Ripple_Ring.

### WaterRippleSystem.cs — `public class WaterRippleSystem : MonoBehaviour`, `[DisallowMultipleComponent]`, sem namespace (padrão do projeto)
Campos serializados (Tooltip em português, com acentos):
`Material stampMaterial`; `int resolution = 512`; `float halfSize = 15f` (tamanho ortográfico do tutorial);
`float cutoff = 0.4f`; `float spacing = 0.25f` (m andados por anel = rate over distance 4); `float idleInterval = 0.66f` (parado: ~1,5 anel/s);
`Vector2 lifetime = new(2f, 3f)`; `Vector2 size = new(3f, 4f)` (diâmetro final em m);
`AnimationCurve sizeOverLife` = chaves (0, 0.07) (0.07, 0.15) (0.76, 0.62) (1, 1) (curva do tutorial);
`AnimationCurve alphaOverLife` = chaves (0, 0) (0.05, 1) (0.45, 1) (1, 0) (gradiente do tutorial);
`float maxDepth = 2f` (pés até 2 m abaixo da superfície geram onda); `float surfaceMargin = 0.25f` (pés até 0,25 m acima também).
Constante `MaxRipples = 256` (buffer circular; o mais antigo é sobrescrito — comentário `shortcut:` explicando o limite).

Comportamento:
- Awake: se `SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null` (servidor dedicado) -> `enabled = false`.
  Cria `RenderTexture(resolution, resolution, 0, RenderTextureFormat.ARGBHalf)` (Clamp, Bilinear, sem mip), um `Mesh` dinâmico (`MarkDynamic`) e um `CommandBuffer` reutilizados.
- Personagens: a cada 1 s, `FindObjectsByType<CharacterManager>(FindObjectsSortMode.None)`; estado por personagem num Dictionary
  (última posição XZ, distância acumulada, último tempo de emissão, se estava na água). Remove entradas destruídas.
  Ignora `!isActiveAndEnabled` e `isDead.Value`.
- Superfície de água num ponto: percorre `StylizedWater3.WaterObject.Instances`; aceita só água plana e horizontal
  (`meshRenderer` habilitado, `sharedMesh.bounds.size.y * |lossyScale.y| < 0.5` e `Vector3.Dot(transform.up, Vector3.up) > 0.95`;
  exclui cascatas); XZ dentro de `meshRenderer.bounds`; altura = `transform.TransformPoint(sharedMesh.bounds.center).y`.
  Na água quando `surfaceY - maxDepth <= pés.y <= surfaceY + surfaceMargin` (pés = `character.transform.position`).
- Emissão (em LateUpdate, uma por personagem por frame no máximo), sempre na altura da superfície:
  ao entrar na água emite na hora; andando, acumula distância XZ e emite a cada `spacing`; parado, a cada `idleInterval`.
  Cada anel: posição XZ, nascimento, vida aleatória em `lifetime`, tamanho aleatório em `size`, rotação aleatória.
- `void Emit(Vector3 position, float now)` e `void RenderRipples(Vector2 centerXZ, float now)` (privados servem; o teste usa reflexão).
  LateUpdate chama `RenderRipples` com `Time.time` e centro = `Camera.main` XZ + forward plano * (halfSize * 0.5), arredondado para o texel (2*halfSize/resolution).
  Sem `Camera.main`: não faz nada.
- `RenderRipples`: sem anel vivo -> limpa a RT uma vez, `_BrassRippleArea = Vector4.zero` e sai (custo zero com ninguém na água).
  Senão monta um quad por anel vivo, em coordenadas locais (x - cx, z - cz, 0), meia aresta = size * sizeOverLife(t) / 2, girado,
  cor = (1,1,1, alphaOverLife(t)); listas reutilizadas (sem alocação por frame).
  CommandBuffer: `SetRenderTarget(rt)`, `ClearRenderTarget(false, true, Color.clear)`,
  `SetGlobalMatrix("_BrassRippleStampVP", GL.GetGPUProjectionMatrix(Matrix4x4.Ortho(-h, h, -h, h, -1, 1), true))`,
  `DrawMesh(mesh, Matrix4x4.identity, stampMaterial, 0, 0)`; `Graphics.ExecuteCommandBuffer`.
  Depois `Shader.SetGlobalTexture("_BrassRippleRT", rt)` e `Shader.SetGlobalVector("_BrassRippleArea", new Vector4(cx, cz, halfSize, cutoff))`.
- OnDisable/OnDestroy: `_BrassRippleArea = Vector4.zero`, libera RT, Mesh e CommandBuffer.
Nada de rede: é visual local; cada cliente roda o seu.

### Cena
Abra `Assets/Scenes/Scene_World_02.unity` (EditorSceneManager.OpenScene; a cena aberta agora é o menu, sem alterações).
Crie o GameObject `Ondas da Água` como filho de `Atmosfera e Agua`, posição local 0, com `WaterRippleSystem` e `stampMaterial` = M_Water_Ripple_Stamp.
Salve a cena só no final, depois dos testes, e confirme que nada mais nela foi tocado. Volte a abrir `Scene_Main_Menu_01.unity` ao terminar.

## Rules
- Unity Editor: das ferramentas unityMCP só `execute_code` funciona para você; faça tudo em C# de Editor por ela.
  `ready_for_tools: false`/`stale_status` em `mcpforunity://editor/state` NÃO bloqueia: confira `EditorApplication.isCompiling`/`isPlaying`.
  Depois de criar .cs/.shader: `AssetDatabase.Refresh()` e, em outra chamada, `EditorUtility.scriptCompilationFailed`.
- Não entre em Play Mode. Nada de commit, push, `git add`, reset, checkout, stash. Não altere `Library/`, `Temp/`, `Logs/`, `obj/`. Não instale pacotes.
- Não use `point` como nome de variável em HLSL (palavra reservada). Comentários em português, com acentos.
- Não altere nenhum material de água existente nem `PC_RPAsset`/renderers.

## Done when (relate cada resultado)
1. Sem erro de compilação C#; `ShaderUtil.ShaderHasError` falso para `Hidden/BrassSouls/Water Ripple Stamp` e para o shader do
   `Agua_Rio_Vilarejo.mat` (forçar reimport de `StylizedWater3_Standard.watershader3` e de `ForwardPass.hlsl`); console sem erros novos.
2. Teste de orientação (execute_code, cena World_02 aberta): instância temporária do sistema; `Emit((10+5, -0.95, 72+5), 0)` e
   `RenderRipples((10, 72), 1.0f)`; ReadPixels da RT: o centróide dos pixels com r > 0.3 deve ficar em (341, 341) ± 15 px
   (uv 0.667). Se sair espelhado em X ou Z, corrija a matriz/ordem e repita. Reporte o centróide medido.
3. Captura: câmera temporária com `renderPostProcessing`, em (10, 6, 62) olhando para (10, -0.95, 72), RT 1920x1080 -> PNG.
   Emita ~12 anéis numa linha de (6,-0.95,72) a (14,-0.95,72) com nascimentos escalonados e `RenderRipples((10,72), agora)`
   para haver anéis de várias idades. Salve `UIReview/Visual/agua_ondas_01.png` e uma sem anéis (`_BrassRippleArea` zerado) `agua_ondas_00.png`.
   Apague câmera e instância temporárias e zere `_BrassRippleArea` no fim.
4. Relatório final curto: arquivos criados/alterados, o diff exato no ForwardPass.hlsl, resultados de 1–3, o que não conseguiu.
