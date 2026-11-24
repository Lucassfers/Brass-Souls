Goal: Reescrever a linha do tempo do despertar do Orc Boss (`start_01` em `ArtSource/Orc/tools/orc_anim.py`): de 560 frames (18,7 s) para 170–200 frames (~6 s), explosiva e ameaçadora, saindo da pose `SLEEP` atual (ajoelhado) e terminando exatamente na pose `BATTLE`.

Contexto (leia antes): `orc_core.py` (solver, `Track` e modos de ease S/L/I/I3/O/IO, modo FK do braço direito `rh_fk`/`rh_pos`/`rh_anat`/`rh_swivel`/`rh_pivot`), `orc_anim.py` inteiro, `orc_fkfit.py` (`fit_key`/`fit_segment` geram as chaves do braço direito), `orc_check.py`, `orc_muscles.py`, `orc_review.py`, `build_orc_intro.py`.
Blender headless: `"D:\Steam\steamapps\common\Blender\blender.exe" -b ArtSource/Orc/Orc_Boss_Intro.blend --python <script>`.

Por que mudar: o despertar atual gasta 4 s acordando, 3 s levantando, exibe o machado, dá três pancadas mornas e só então ruge. O jogador fica 18 s olhando sem sentir perigo. Um boss de souls-like acorda como uma armadilha disparando: imobilidade, estalo, violência.

Batidas (frames do solver, base 1, 30 fps; tolerância de ±4 frames em cada uma):
1. f1 — `SLEEP` exata (igual a `pose_idle(1)`).
2. f1–6 Estalo: a respiração corta, a cabeça sobe de uma vez e crava no jogador (à frente, +Z); tranco nos ombros. Sai rápido (ease 'O').
3. f6–18 Encarada: quase imóvel, só o peito enchendo. É o "ele te viu".
4. f18–44 Levantada explosiva: joga o peso sobre o pé esquerdo e empurra no cajado (ponta do cabo fixa no chão, `rh_pivot`); o quadril sobe rápido, passa do ponto e assenta. O pé direito sai de trás e pisa aberto, com peso, até ~f44.
5. f40–66 Arranca o machado do chão e ergue acima da cabeça com as duas mãos (`lh_w` -> 1), peito aberto. No topo, 4–6 frames quase parado (antecipação).
6. f66–71 Pancada única: do topo ao chão em ~5 frames, impacto à frente dele. O corpo desaba junto com o golpe.
7. f71–86 Hold: machado cravado (`axe_contact=1`), o corpo afunda mais uns 3 frames; depois a cabeça sobe e encara o jogador por cima do machado.
8. f86–110 Arranca o machado, contrai e inspira (antecipação do rugido).
9. f110–152 Rugido na direção do jogador: explode em ≤6 frames, peito aberto, cabeça à frente/alto, braços abertos, `apply_tremble` durante o hold, cabeça varrendo de leve de um lado ao outro.
10. f152–END Pisa na base e fecha exatamente em `BATTLE` (manter `END_BLEND`, `TARGET_Q`, `TARGET_LOC`, `ROOT_SHIFT` como estão).

Reaproveite o que já está validado: a 3ª pancada (frames antigos 386–426), o rugido (427–516) e a entrada na base (516–560) têm poses de corpo e chaves FK do braço direito boas — re-temporize essas poses para os frames novos. Apague as fases 1–3 e as pancadas 1 e 2. Só o trecho novo (estalo + levantada a partir do joelho + subida até o topo do golpe) precisa de poses e ajuste FK novos (`orc_fkfit.py`).

Princípios: contraste de tempo (parado -> explosão), nada de interpolação mole; movimento rápido em ≤6 frames, holds curtos, overshoot e assentamento; o quadril lidera, o peso é de bicho de 300 kg.

Armadilhas conhecidas deste rig:
- Punho direito em "S" (Forearm Twist + Hand In-Out altos): braço direito autoral em FK, machado acompanha; machado só guia a mão nos holds de impacto.
- Deixar o machado guiar a mão satura o punho e faz o braço pular de solução entre frames: confira saltos por frame.
- `MUSCLE_FIT` subestima extremos; não há checagem automática de joelho no chão (use `mesh_lowest()`).
- `key_frames_start()` e o `keep` de `build_orc_intro.py` têm faixas de frame fixas (golpes, 424–442, 450–514): refaça para os frames novos (um key por frame em golpe, hold de impacto e tremor do rugido).

Files (só estes):
- `ArtSource/Orc/tools/orc_anim.py`
- `ArtSource/Orc/tools/build_orc_intro.py` (só o conjunto `keep`, se necessário)
- `ArtSource/Orc/tools/orc_core.py` e `orc_fkfit.py` — apenas mudança aditiva, sem alterar o efeito do que já existe. NÃO mexer em `SLEEP` nem em `pose_idle`.
- `.boss/check_wake.py` (novo), `.boss/renders/*.png` (novos).

Rules:
- NÃO salvar o `.blend`, NÃO exportar FBX, NÃO tocar em `Assets/`, `Library/`, `Temp/`.
- Nada de git (commit, checkout, reset, stash). Não instalar pacotes.
- Comentários em português, no estilo do arquivo.
- Itere olhando os renders (grade de frames): gere, abra, corrija. Não declare pronto sem ter olhado.
- Se o render não funcionar em headless/sandbox, diga claramente e entregue só os números.

Done when: `blender -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/check_wake.py` termina sem erro e imprime, para `pose_start` em 1..END:
- `END` entre 170 e 200; frame do impacto e duração de cada batida;
- `analyze(pose_start, range(1, END+1), TRACKS)`: reach_n = 0, axe_pen_n = 0, foot_pen_n = 0, slide_n = 0, elbow_jump_n = 0; `pops` só dentro dos ~6 frames do golpe e da explosão do rugido (liste os que sobrarem);
- `muscle_scan`: nenhum |músculo| > 1,0; fora do golpe/impacto, ≤ 0,9;
- `mesh_lowest()` ≥ -0.01 m amostrando de 2 em 2 frames;
- frame 1 == `pose_idle(1)` e frame END == `TARGET` (diferença máxima < 0,01° e < 0,01 cm, descontado `ROOT_SHIFT`);
- grava `.boss/renders/wake_q34.png`, `wake_side.png` e `wake_front.png` (grades de 4 em 4 frames, com o número do frame legível).
No fim, escreva em 6 linhas: frames de cada batida, o que os números deram e o que ficou duvidoso.
