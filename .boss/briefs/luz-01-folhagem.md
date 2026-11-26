# luz-01 — folhagem recebe luzes pontuais e escurece à noite (shader + WorldAtmosphere)

Projeto `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque). A árvore tem alterações locais de outras
tarefas: CONHECIDAS e AUTORIZADAS; não mexa nelas nem pare por causa delas. Nada de commit/push/add/reset/checkout/stash. Nunca
altere `Library/`, `Temp/`, `Logs/`, `obj/`. Não instale pacotes. URP 17.0.4, renderer em Forward+.

## Pedido do usuário
"As luzes ou props que deveriam ser brilhantes não iluminam nada; quero testar o jogo um pouco mais escuro com as luzes de fato
iluminando." Diagnóstico do Claude: `Assets/Art/Environment/Shaders/AnimeFoliage.shader` (árvores Genshin, hera, flores e folhas
das floreiras) (1) só usa a luz principal: nenhuma luz pontual chega nas folhas; (2) tem preenchimento CONSTANTE
(`illumination = 0.65 + 0.35 * sun...` e `skyFill = saturate(SH + 0.25)`): à noite as copas ficam ~65% acesas, verde-vivas.

## Fazer
1. `AnimeFoliage.shader`, passe `ForwardLit`:
   - `#pragma multi_compile _ _ADDITIONAL_LIGHTS` e `#pragma multi_compile _ _FORWARD_PLUS`. Laço de luzes adicionais igual ao de
     `Assets/Art/Environment/Shaders/GrassLit.shader` (linhas ~170-182: `InputData` com `positionWS` e
     `normalizedScreenSpaceUV`, `GetAdditionalLightsCount()`, `LIGHT_LOOP_BEGIN/END`, `GetAdditionalLight(lightIndex, positionWS)`).
   - Contribuição: `color += albedo * light.color * light.distanceAttenuation * wrapL * _PointLightStrength`, com
     `wrapL = saturate(dot(n, light.direction) * 0.5 + 0.5)` (folha é translúcida: luz dos dois lados). Antes da névoa, depois da
     oclusão de vértice (a oclusão também escurece a luz pontual). Propriedade nova `_PointLightStrength` ("Luz de lampiões", Range
     0-3, padrão 1) no bloco Properties e no CBUFFER (mesma ordem em todos os passes: o CBUFFER está no HLSLINCLUDE).
   - Escurecimento noturno por global: `float _BrassFoliageNight;` FORA do CBUFFER (global; não setado = 0 = visual atual idêntico).
     Multiplique as duas constantes de preenchimento (0.65 em `illumination` e 0.25 em `skyFill`) por `(1 - 0.85 * _BrassFoliageNight)`.
     Nada mais muda no visual de dia.
2. `Assets/Scripts/Environment/WorldAtmosphere.cs`: campo novo
   `[Header("Folhagem")] [Tooltip("0 = dia (padrão). Perto de 1 = noite: tira o brilho próprio das folhas.")] [SerializeField, Range(0f, 1f)] float foliageNight = 0f;`
   e em `Apply()`: `Shader.SetGlobalFloat("_BrassFoliageNight", foliageNight);` (junto dos outros RenderSettings). Não mude o resto.
3. Compile na Unity: só `execute_code` funciona para você (C# 6). Se estiver em Play, saia. `AssetDatabase.ImportAsset` do shader e
   do script, espere `EditorApplication.isCompiling == false`, confira `ShaderUtil.ShaderHasError(shader) == false` e mensagens
   (`ShaderUtil.GetShaderMessages`), e console sem erro de compilação.

## Files
`Assets/Art/Environment/Shaders/AnimeFoliage.shader`, `Assets/Scripts/Environment/WorldAtmosphere.cs`. Mais nada (não mexa em cena,
materiais, prefabs).

## Done when
1. Shader sem erro/aviso novo; script compilado; console limpo de erros novos.
2. Prova de que o dia não mudou: com `_BrassFoliageNight` = 0, captura de uma árvore na `Scene_World_02` igual à de antes da mudança
   (faça a "antes" ANTES de editar): câmera temporária (`UniversalAdditionalCameraData.renderPostProcessing = true`, FOV 60,
   RenderTexture 1280x720, PNG, destrua tudo depois) em `UIReview/Visual/luz/folhagem_antes.png` e `folhagem_depois.png` de
   `(1.0,2.5,44.0)` olhando `(3.6,1.2,48.4)`. Diferença média de pixel < 1%.
3. `folhagem_noite.png`: mesma pose com `Shader.SetGlobalFloat("_BrassFoliageNight", 0.8f)` temporário (volte para o valor de antes
   depois). Não salve a cena (só leitura; se precisar abrir a cena, ela já está aberta no Editor).
4. Relatório curto com o diff dos 2 arquivos.
