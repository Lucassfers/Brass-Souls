Goal: Exportar AGORA só o clipe de sono novo do Orc Boss (`start_idle_01`) para a Unity, por cima de `Assets/Art/Animations/Humanoid/Orc/Orc_Warrior_start_idle_01.fbx`, para o usuário ver a pose no Editor. O despertar (`start_01`) está sendo editado por outro agente neste momento: não exporte nem toque nele.

Contexto: `ArtSource/Orc/tools/build_orc_intro.py` mostra como carregar `orc_core.py` + `orc_anim.py` num namespace e gerar/reduzir/deslocar a ação do idle; `export_orc_intro.py` tem as opções exatas do `export_scene.fbx` (use as mesmas, com a malha `anim_dummy_mesh`); `orc_verify.py` tem `verify_action`.
Blender headless: `"D:\Steam\steamapps\common\Blender\blender.exe" -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/export_idle_now.py`

Passos:
1. Escreva `.boss/export_idle_now.py` (autocontido): carrega o namespace, gera só `start_idle_01` (`make_action` com `pose_idle`/`key_frames_idle()`, `cyclic=True`), `reduce_action(idle, {1, 76, 151})`, roda `verify_action` contra `pose_idle` em todos os frames ANTES do `shift_action(idle, -1)`, depois desloca e exporta.
2. Arquivo de saída: `Assets/Art/Animations/Humanoid/Orc/Orc_Warrior_start_idle_01.fbx`; nome do take = `start_idle_01` (o `.meta` existente casa por `takeName`; frames 0–150).
3. NÃO salve o `.blend`.
4. `orc_anim.py` pode estar no meio de uma edição: se o carregamento falhar, espere 60 s e tente de novo (até 5 vezes). Não corrija o arquivo.
5. Unity (via `unityMCP`; o Editor está aberto): atualize os assets, confirme que o clipe `start_idle_01` tem 5,0 s e loop ligado, e leia o console atrás de erro/aviso sobre esse FBX (em especial "Copied Avatar Rig Configuration mis-match"). Não salve cena nem prefab, não entre em Play.

Files (só estes):
- `.boss/export_idle_now.py` (novo)
- `Assets/Art/Animations/Humanoid/Orc/Orc_Warrior_start_idle_01.fbx` (sobrescrito)

Rules:
- Não tocar em nenhum arquivo de `ArtSource/`, nem em `.meta`, `Orc_Warrior_start_01.fbx`, cenas, prefabs, `Orc.controller`, scripts, `Library/`, `Temp/`.
- Não pode sobrar `start_idle_01.fbx` sem o prefixo `Orc_Warrior_`.
- Nada de git (commit, checkout, reset, stash). Não instalar pacotes.

Done when: o script termina com código 0 imprimindo `verify_action` com pé ≤ 0,3 cm e rotação ≤ 1,0°; `git status --short Assets ArtSource` mostra de novo apenas `Orc_Warrior_start_idle_01.fbx` (além do que já estava modificado antes); relato final em 4 linhas com os números do `verify_action`, a duração do clipe na Unity e os avisos do console (ou "nenhum").
