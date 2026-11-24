Goal: Regenerar as ações `start_idle_01` e `start_01` no `ArtSource/Orc/Orc_Boss_Intro.blend` a partir do `orc_anim.py` atual, exportar os dois FBX por cima dos que o projeto Unity já usa e validar o resultado na Unity. A coreografia já está aprovada: NÃO altere poses nem tempos.

Contexto: `ArtSource/Orc/tools/build_orc_intro.py` (gera e reduz as ações), `export_orc_intro.py` (exporta FBX), `orc_verify.py` (`verify_action`, `foot_slide`). Os scripts foram escritos para rodar dentro do Blender; rode em headless:
`"D:\Steam\steamapps\common\Blender\blender.exe" -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/build_export.py`

Passos:
1. `.boss/build_export.py`: executa `build_orc_intro.py`; roda `verify_action` nas duas ações (todos os frames) e `foot_slide` no `start_01`; se passar, salva o `.blend` e executa a exportação.
2. Os FBX do projeto chamam-se `Orc_Warrior_start_idle_01.fbx` e `Orc_Warrior_start_01.fbx` (em `Assets/Art/Animations/Humanoid/Orc/`), mas `export_orc_intro.py` grava `start_idle_01.fbx`/`start_01.fbx`. Corrija o nome do arquivo no script (prefixo `Orc_Warrior_`), mantendo o nome do take (`start_idle_01`, `start_01`) — o `.meta` casa pelo `takeName`. Não podem sobrar FBX novos sem prefixo na pasta.
3. Em `Orc_Warrior_start_01.fbx.meta`, troque só `lastFrame: 559` pelo último frame novo (`END - 1`, com `END` lido de `orc_anim.py`). Nenhum outro campo do `.meta`; o `.meta` do idle não muda (continua 0–150). GUIDs e `internalID` intactos: o `Orc.controller` aponta para eles.
4. Unity (via `unityMCP`; o Editor está aberto, só você usa o Editor agora): atualize os assets e valide:
   - console sem erro/aviso novo sobre esses FBX (em especial "Copied Avatar Rig Configuration mis-match");
   - clipe `start_01` com duração (END-1)/30 s e `start_idle_01` com 5,0 s e loop ligado;
   - instancie temporariamente `Assets/Prefabs/Characters/Orc_Warrior_Boss.prefab` (HideFlags.DontSave, destruir no fim, sem salvar cena nem prefab, sem entrar em Play), amostre os dois clipes frame a frame e, com `HumanPoseHandler`, informe o máximo |músculo| e o frame para Forearm Twist, Hand Down-Up, Hand In-Out e Arm Twist In-Out de cada braço, e o maior salto de rotação por frame (Quaternion.Angle) com osso e frame;
   - se houver ferramenta de captura, salve `.boss/renders/unity_sleep.png` e 4 quadros do despertar (`unity_wake_<frame>.png`).

Files (só estes):
- `ArtSource/Orc/Orc_Boss_Intro.blend` (ações regeneradas)
- `ArtSource/Orc/tools/export_orc_intro.py` (nome do arquivo de saída)
- `Assets/Art/Animations/Humanoid/Orc/Orc_Warrior_start_idle_01.fbx`, `Orc_Warrior_start_01.fbx`
- `Assets/Art/Animations/Humanoid/Orc/Orc_Warrior_start_01.fbx.meta` (só `lastFrame`)
- `.boss/build_export.py`, `.boss/renders/unity_*.png` (novos)

Rules:
- Não tocar em `orc_anim.py`, `orc_core.py`, cenas, prefabs, `Orc.controller`, scripts C#, `Library/`, `Temp/`.
- Nada de git (commit, checkout, reset, stash). Não instalar pacotes.
- Se o Blender criar `ArtSource/Orc/Orc_Boss_Intro.blend1` ao salvar, apague só esse arquivo (não toque em outros `.blend1`).
- Se `verify_action` falhar ou a Unity acusar erro, pare e relate — não "conserte" mexendo na animação.

Done when:
- `build_export.py` termina com código 0 imprimindo `verify_action` (pé ≤ 0,3 cm, rotação ≤ 1,0° contra o solver nas duas ações) e `foot_slide` sem ocorrências;
- `git status --short` mostra apenas os arquivos listados em Files (mais `orc_anim.py`, já alterado antes);
- o relato final traz: END, duração dos clipes na Unity, tabela de músculos máximos, maior salto por frame, e qualquer aviso do console.
