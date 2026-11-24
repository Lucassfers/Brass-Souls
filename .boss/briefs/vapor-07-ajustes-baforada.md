Goal: calibrar as baforadas da Caldeira da Ordem (valores já testados pelo Claude) e dar mais leitura de volume aos puffs.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Art/Environment/Shaders/VaporPuff.shader
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Puff.mat
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Volume.mat
- Assets/Scripts/Environment/CaldeiraVisual.cs
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (SÓ pela Unity, via execute_code)

## VaporPuff.shader (acréscimos; o resto fica igual)
1. Base sombreada (nuvem anime tem o fundo mais escuro mesmo com sol de frente): depois de calcular lightTerm, lightTerm *= lerp(1.0 - _BottomShade, 1.0, saturate(nWS.y * 0.5 + 0.5)). Prop _BottomShade Range(0,1) = 0.4.
2. Borda prateada na contraluz: camForward = -UNITY_MATRIX_V[2].xyz; backlit = saturate(dot(L.direction, camForward)); rim = pow(1.0 - saturate(nS.z), _RimPower) (nS = normal da esfera, antes dos lóbulos); lightTerm = saturate(lightTerm + rim * backlit * _RimStrength). Props _RimStrength Range(0,2) = 0.8, _RimPower = 3.
3. Tom menos creme: lightTint = lerp(float3(1,1,1), lightTintAtual, _LightTintAmount). Prop _LightTintAmount Range(0,1) = 0.5.
Props novas no CBUFFER UnityPerMaterial e no material com esses valores.

## Caldeira_Vapor_Volume.mat
_TopFade: 0.1, _TopThin: 0.5. Mais nada.

## CaldeiraVisual.cs
- Default de vaporOcioso = 0.1f; default de puffsPorBaforada = 4.
- Em Baforada: startSize = Random.Range(0.35f, 0.55f) * tamanho (era 0.45–0.7).

## Prefab (Unity, LoadPrefabContents/SaveAsPrefabAsset/UnloadPrefabContents)
- CaldeiraVisual: vaporOcioso = 0.1, puffsPorBaforada = 4 (valores serializados no prefab também).
- "Vapor Baforadas": posição local (0, 0.18, 0); main.startSpeed 1.8..2.4; limitVelocityOverLifetime.limit 0.6; sizeOverLifetime = curva (0, 0.45), (0.3, 1.0), (1, 2.6) com tangentes suaves.
- Não mude mais nada no prefab.

Unity (unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): Refresh; ShaderUtil.ShaderHasError == false para "BrassSouls/Environment/Vapor Puff" e GetShaderMessages sem erro; console sem erro C#; conferir os valores no prefab e nos materiais. Não abra nem salve cenas.

Done when: compila; valores conferidos; git status sem mudanças fora da lista.
