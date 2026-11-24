Goal: Levar a animação "Activate_Caldeira_Da_Ordem_01" para um .blend editável pelo usuário (personagem Synty do Player + caldeira com a válvula animada) e deixar a volta Blender→Unity pronta e validada.

Contexto:
- Clipe atual: `Assets/Art/Animations/Humanoid/_Core/Interaction/Activate_Caldeira_Da_Ordem_01.anim`. É humanoid em espaço de músculos, 3,3 s, 30 fps, com root motion. Foi gerado por `ArtSource/Caldeira/tools/CaldeiraActivateBuilder.cs`.
- Use o mesmo esquema de execução: um .cs fora de Assets compilado em memória via Unity MCP `execute_code`. Veja o cabeçalho do builder e `ArtSource/FogWall/tools/FogPassBuilder.cs`.
- Personagem: `Assets/Prefabs/Characters/Player.prefab`, modelo `Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx` (modular: só algumas peças ficam ativas no Player).
- Caldeira: `Assets/Art/Environment/Props/Caldeira/Models/Caldeira_Ordem.fbx` + texturas em `.../Caldeira/Textures/`. No jogo, o jogador é colocado no ponto local `(0.213056, 0, 1.009177)` com yaw local de 181° em relação à raiz do prefab `Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab`.
- Contrato da válvula (eixo/sinal do `CaldeiraVisual` no prefab): 0° até 0,55 s; smoothstep 0→120° em 0,55–1,00; parada em 1,00–1,15; smoothstep 120→240° em 1,15–1,60. A caldeira acende em 1,60 s.
- Blender 5.3: `"D:\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python-exit-code 1 --python <script>`.
- Referência de FBX humanoid importado no projeto: `Pass_Through_Fog_01_old.fbx` + `.meta` na mesma pasta do clipe.

Passos:
1. Unity → dados: numa PreviewScene, toque o clipe no Player.prefab com `applyRootMotion` ligado (`cullingMode` AlwaysAnimate) e amostre os frames 0..99. Para cada frame, grave em JSON a matriz de mundo de todos os ossos do esqueleto Synty e do GameObject raiz. Grave também quais SkinnedMeshRenderers estão ativos no Player.prefab. Saída: `ArtSource/Caldeira/anim/caldeira_activate_bake.json`.
2. Blender (`ArtSource/Caldeira/tools/build_caldeira_blend.py`) gera `ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend`:
   - importa `ModularCharacters.fbx`, esconde e apaga as peças que não estão ativas no Player, e mantém a armature + as malhas visíveis com material/cor legível;
   - action "Activate_Caldeira_Da_Ordem_01" na armature com uma chave em todo frame (0–99), convertendo Unity (Y-up, mão esquerda) → Blender corretamente;
   - root motion no osso raiz do esqueleto, se existir; senão, no objeto armature. Diga qual usou;
   - a caldeira importada do FBX, com textura, na posição relativa certa ao personagem, e a válvula (objeto `Caldeira_Valvula`) com chaves seguindo o contrato. O Éter ganha emissão ligada a partir do frame 48 (opcional, se for simples);
   - cena: 30 fps, frames 0–99, um plano de chão, uma câmera em 3/4 enquadrando os dois e uma luz;
   - coleções nomeadas em português: "Personagem", "Caldeira", "Cena";
   - salve o .blend.
3. Volta (`ArtSource/Caldeira/tools/export_caldeira_anim.py`): roda sobre o .blend e exporta `Assets/Art/Animations/Humanoid/_Core/Interaction/Activate_Caldeira_Da_Ordem_01.fbx`:
   - só a armature + a animação (e uma malha skinned, se for preciso para o bind pose);
   - cm/escala compatível, Y-up, 30 fps, sem leaf bones.
   No `.meta` do FBX:
   - Humanoid copiando o avatar do ModularCharacters (o mesmo que o Player usa);
   - clipe "Activate_Caldeira_Da_Ordem_01" de 0 a 99, sem loop;
   - root motion configurado para reproduzir o mesmo deslocamento do .anim.
   NÃO mude o Humanoid.controller: ele continua apontando para o .anim.
4. Validação da ida e volta (rode já, com a animação sem edição):
   - no Blender, compare a posição da cabeça de cada osso com o JSON em todos os frames (erro máx ≤ 1 mm);
   - na Unity, compare o clipe do FBX exportado com o .anim (músculos, máx ≤ 0,01; deslocamento do root no fim ≤ 1 cm). Imprima os números.
5. Renders de conferência (Workbench, 1000 px) do .blend nos frames 0, 24, 40, 51, 66, 99: `UIReview/Visual/caldeira_blend_f<NN>.png`.

Files (só estes):
- ArtSource/Caldeira/tools/CaldeiraAnimExport.cs (novo, execute_code)
- ArtSource/Caldeira/tools/build_caldeira_blend.py, ArtSource/Caldeira/tools/export_caldeira_anim.py (novos)
- ArtSource/Caldeira/anim/caldeira_activate_bake.json (gerado)
- ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend (gerado)
- Assets/Art/Animations/Humanoid/_Core/Interaction/Activate_Caldeira_Da_Ordem_01.fbx (+ .meta)
- UIReview/Visual/caldeira_blend_*.png
NÃO altere cenas, prefabs, o controller, scripts em Assets, o .anim, nem rode git que altere estado. Árvore git suja com outras tarefas: não toque. NÃO instale pacotes.
Unity MCP: só `execute_code`. Não entre em Play Mode.

Done when: os dois scripts Blender terminam com exit 0, o .blend e o .fbx existem, os números do passo 4 estão dentro dos limites e os renders existem. Relatório: onde ficou o root motion, os números da validação e os comandos para reexportar depois que o usuário editar.
