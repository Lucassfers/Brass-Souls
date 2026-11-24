Goal: Colocar a "Caldeira da Ordem" na Unity como prefab pronto, com estados DESLIGADA e LIGADA animados (ponteiro tremendo no máximo, vapor, Éter pulsando, luz).

Contexto:
- FBX: `Assets/Art/Environment/Props/Caldeira/Models/Caldeira_Ordem.fbx` (gerado por `ArtSource/Caldeira/build_caldeira.py`; NÃO edite o FBX nem o script). Hierarquia: Caldeira_Ordem (mesh, 4 submeshes/materiais: Caldeira_Latao, Caldeira_Ferro, Caldeira_Pedra, Caldeira_Eter) com filhos Caldeira_Ponteiro, Caldeira_Valvula e empties Caldeira_Fumaca_Chamine, Caldeira_Fumaca_Apito, Caldeira_Luz.
- Eixos LOCAIS reportados pelo Blender (confira na Unity): Ponteiro gira em (0,0,-1), +270° = mínimo→máximo. Válvula gira em (-0.099776, 0.688453, 0.718386). Se na Unity o sentido estiver invertido, corrija com um campo/sinal no script e diga no relatório.
- Texturas: `Assets/Art/Environment/Props/Caldeira/Textures/Caldeira_Albedo.png` e `Caldeira_Emission.png` (atlas único para os 4 materiais).
- Pipeline URP 17 (shader `Universal Render Pipeline/Lit`). Cor do Éter #2EE6F0. Proibido laranja/fogo.
- Prévias do visual esperado: `.boss/renders/caldeira2_on_34.png` e `caldeira2_off_34.png`.

Files (só estes; crie as pastas que faltarem):
- Assets/Art/Environment/Props/Caldeira/Models/Caldeira_Ordem.fbx.meta (import settings)
- Assets/Art/Environment/Props/Caldeira/Textures/*.png.meta
- Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Latao.mat, Caldeira_Ferro.mat, Caldeira_Pedra.mat, Caldeira_Eter.mat, Caldeira_Vapor.mat (+ .meta)
- Assets/Scripts/Environment/CaldeiraVisual.cs (+ .meta)
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (+ .meta)
- UIReview/Visual/caldeira_unity_*.png (capturas de verificação; pasta ignorada pelo git)
NÃO abra/salve/modifique nenhuma cena (.unity), nenhum outro prefab, nem ProjectSettings.

1) Import: scale 1, sem animação, sem câmeras/luzes, materiais remapeados (ModelImporter.AddRemap) para os .mat criados. Texturas: sRGB, mipmaps, filtro Bilinear, max 1024.
2) Materiais URP Lit: os 4 usam Caldeira_Albedo como _BaseMap (base color branca), smoothness baixa (~0.25 latão, ~0.15 ferro, ~0.05 pedra), metallic 0 (estilo anime; o metal fica pela textura). Caldeira_Eter: _EMISSION ligado, _EmissionMap = Caldeira_Emission, _EmissionColor = #2EE6F0 * intensidade HDR ~3. Caldeira_Vapor: partícula macia (procure no projeto um material/textura de fumaça ou puff suave que sirva, ex. em Assets/Addons; senão URP `Particles/Unlit` transparente com a textura Default-Particle), branco levemente azulado.

3) CaldeiraVisual.cs (MonoBehaviour puro, SEM Netcode; quem chamar decide o estado depois). Estilo do projeto: ver Assets/Scripts/Environment/WorldAtmosphere.cs (comentários em português).
   API: `public bool IsLit`; `public void SetLit(bool lit, bool instant = false)`; `[SerializeField] bool startLit`.
   Referências serializadas: Renderer do corpo + índice do submesh do Éter, Transform ponteiro, Transform valvula, ParticleSystem vaporChamine, ParticleSystem vaporApito, Light luzEter. Eixos de rotação como campos Vector3 (default = os do Blender) — rotacione a partir da rotação local inicial guardada no Awake.
   Cor/emissão via MaterialPropertyBlock no submesh do Éter (Renderer.SetPropertyBlock(mpb, index)), sem instanciar material.
   - DESLIGADA: emissão 0 e _BaseColor escurecido (ciano acinzentado escuro, como o render off), ponteiro em 0°, partículas paradas e limpas, luz desligada.
   - ACENDER (SetLit(true) não instantâneo, ~2,5 s): válvula dá ~1,5 volta com ease; ponteiro sobe 0°→270° com overshoot e assentamento; emissão e luz rampam de 0 ao máximo com um "flicker" de partida; rajada forte de vapor na chaminé (Emit burst) e depois vapor contínuo; um puff do apito ao chegar no máximo.
   - LIGADA (loop): ponteiro perto do máximo (≈255°–270°) tremendo como máquina sob pressão = Perlin lento (±4°) + tremor rápido de alta frequência (±1,2°) + "coices" ocasionais (a cada 3–7 s, salto rápido de 6–10° e volta); Éter pulsando devagar (~0,3 Hz, ±20% de intensidade) com a luz acompanhando; apito solta um puff curto a cada 6–12 s (aleatório).
   - APAGAR (SetLit(false) não instantâneo): rampa de 1 s para o estado desligado, ponteiro cai para 0.
   - No editor fora do Play: OnValidate aplica o estado `startLit` instantaneamente (sem tremor) para dar para ver ligada/desligada no Inspector. ContextMenu "Acender" / "Apagar" para testar no Play Mode.
   - Use Time.deltaTime; nenhum GetComponent/alocação no Update.
4) Partículas (Shuriken, filhas dos empties de fumaça, Simulation Space World): vapor estilizado branco-azulado, tamanho crescendo (0,15→0,9 m), alpha some no fim, sobe 0,8–1,4 m/s, leve noise, vida 2–3 s, ~8/s na chaminé; apito: jato fino lateral, só por burst. Sem colisão, sem sombras.
5) Luz: Point, cor #2EE6F0, range ~4, intensidade ~2,5 no pico, sem sombra, posicionada no empty Caldeira_Luz.
6) Prefab "Caldeira da Ordem": raiz com CaldeiraVisual (startLit = false) e referências preenchidas; modelo como filho; colisores simples para o jogador não atravessar (BoxCollider na base + CapsuleCollider no corpo), layer padrão do ambiente (veja qual layer prefabs de ambiente como `Assets/Prefabs/Interactable Objects/Fog Wall Interactable.prefab` usam; não crie layer).

Como trabalhar no Editor: use o unityMCP SOMENTE via `execute_code` (C# no Editor) e `script_apply_edits`; outras ferramentas do MCP são rejeitadas. `ready_for_tools: false`/`stale_status` em mcpforunity://editor/state NÃO bloqueia — verifique `EditorApplication.isCompiling`/`isPlaying` via execute_code. Depois de criar o .cs, chame `AssetDatabase.Refresh()` e espere compilar antes de usar o tipo. Não entre em Play Mode.

Verificação (Done when):
- Console sem erros de compilação.
- Prefab existe, CaldeiraVisual com todas as referências não nulas (imprima a lista).
- Em uma PreviewScene (EditorSceneManager.NewPreviewScene, nada salvo em cena) instancie o prefab, uma luz direcional neutra e uma câmera temporária (renderiza num RenderTexture e grava PNG): `UIReview/Visual/caldeira_unity_off.png` (SetLit(false,true)) e `caldeira_unity_on.png` (SetLit(true,true) + ParticleSystem.Simulate(2f) para o vapor aparecer), ângulo 3/4 frontal elevado a ~3 m. Feche a preview scene depois.
- Relatório: arquivos criados, eixo/sinal final do ponteiro e da válvula, layer usada.

Rules: árvore git suja com muitas alterações de outras tarefas — você está AUTORIZADO a trabalhar sobre ela, mas NÃO toque em nada fora dos Files listados e não rode git que altere estado.
