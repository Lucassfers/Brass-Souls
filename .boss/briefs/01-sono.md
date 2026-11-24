Goal: Substituir a pose de sono do Orc Boss (dict `SLEEP` em `ArtSource/Orc/tools/orc_anim.py`) por uma pose de "sentinela ajoelhada dormente" e provar com números e renders que ela funciona no loop `start_idle_01`.

Contexto (leia antes): `ArtSource/Orc/tools/orc_core.py` (solver: `evaluate(P)`, `Track`, `humanoid_check`, `muscles`), `orc_anim.py` (poses e linha do tempo), `orc_review.py` (renders Workbench, `mesh_lowest`, `axe_clearance`), `orc_check.py` (`analyze`), `orc_muscles.py` (`muscle_scan`), `build_orc_intro.py` (mostra como carregar `orc_core.py` + `orc_anim.py` no mesmo namespace).
Blender headless: `"D:\Steam\steamapps\common\Blender\blender.exe" -b ArtSource/Orc/Orc_Boss_Intro.blend --python <script>`.

Por que mudar: hoje o orc dorme sentado no chão, pernas abertas com os joelhos para cima e o tronco enrolado ~130° — a cabeça fica pendurada entre as próprias pernas e a leitura é obscena. Precisa parecer um boss de souls-like adormecido: digno, pesado, ameaçador mesmo parado.

Pose pedida (frente do orc = +Z, direita dele = -X, unidades em cm):
- Ajoelhado no joelho DIREITO: joelho direito no chão, canela para trás, pé direito atrás apoiado nos dedos. Pé ESQUERDO plantado inteiro à frente, joelho esquerdo erguido a ~90°.
- Quadril baixo, peso para trás, quase sentado sobre o calcanhar direito (descanso, não posição de largada).
- Tronco quase ereto: soma dos pitches hip_rot+sp1+sp2+sp3 entre 10° e 25° para a frente. Ombros caídos e pesados. Nada de coluna em "C".
- Cabeça baixa pelo pescoço: neck+head somam 30° a 45° de flexão, com poucos graus de yaw/roll para o lado do machado (cochilando contra o braço). O rosto fica escondido, mas a cabeça fica à frente do peito e bem acima dos joelhos.
- Machado em pé como cajado do lado direito: ponta do cabo (pommel) apoiada no chão, lâmina para cima, mão direita segurando (o machado é rígido na mão direita). Braço direito relaxado, cotovelo dobrado.
- Mão esquerda: antebraço apoiado sobre a coxa/joelho esquerdo (modo `lh_knee`).
- Respiração: manter a camada `apply_breath` (ciclo de 150 frames), funda e lenta; pode aumentar a amplitude em ombros/costas se ficar invisível com o tronco ereto. A ponta do cabo não pode sair do lugar durante o loop.

Armadilhas conhecidas deste rig:
- Punho direito "em S": Forearm Twist ~0,6 junto com Hand In-Out ~0,8 já fica feio. Em pose de descanso, mirar perto do punho do idle de combate (Forearm Twist ~0,22 / Hand Down-Up ~-0,1 / Hand In-Out ~0,18) e deixar o machado acompanhar a mão, não o contrário.
- `MUSCLE_FIT` subestima combinações extremas: fique longe dos limites.
- Não há checagem automática de joelho abaixo do chão: use `mesh_lowest()` e olhe o render.

Files (só estes):
- `ArtSource/Orc/tools/orc_anim.py` — dict `SLEEP`, `pose_idle`, `apply_breath` se precisar. `SLEEP` deve continuar com o mesmo conjunto de chaves (a linha do tempo de `start_01` faz `key(1, **SLEEP)`). O `start_01` atual vai ficar incoerente com a pose nova: tudo bem, ele será reescrito no próximo brief — mas o arquivo tem de continuar carregando sem exceção.
- `ArtSource/Orc/tools/orc_core.py` — somente se faltar um controle; mudança aditiva, sem alterar o efeito dos parâmetros existentes.
- `.boss/check_sleep.py` (novo) e `.boss/renders/*.png` (novos).

Rules:
- NÃO salvar o `.blend`, NÃO exportar FBX, NÃO tocar em `Assets/`, `Library/`, `Temp/`.
- Nada de git (commit, checkout, reset, stash). Não instalar pacotes.
- Comentários em português, no estilo do arquivo.
- Itere olhando os renders: gere, abra a imagem, corrija. Não declare pronto sem ter olhado.
- Se o render Workbench não funcionar em modo headless/sandbox, diga isso claramente no fim e entregue só os números — não invente resultado.

Done when: `blender -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/check_sleep.py` termina sem erro e imprime, para `pose_idle` nos frames 1..151:
- `analyze`: reach_n = 0, axe_pen_n = 0, foot_pen_n = 0, pops_n = 0, elbow_jump_n = 0;
- `muscle_scan`: nenhum |músculo| > 0,85, e Forearm Twist / Hand In-Out do braço direito ≤ 0,5;
- `mesh_lowest()` ≥ -0.01 m no frame 1 (nada afunda no chão) e `axe_clearance()["inside"] == {}`;
- deslocamento máximo da ponta do cabo ao longo do loop ≤ 0,3 cm; pose do frame 151 == frame 1;
- altura do osso `head.x` e a soma de pitches do tronco/cabeça impressas, dentro das faixas acima;
- grava `.boss/renders/sleep_front.png`, `sleep_side.png`, `sleep_q34.png`, `sleep_back.png`, `sleep_left.png` (640 px, frame 1) e `.boss/renders/sleep_loop_q34.png` (grade com os frames 1, 31, 61, 91, 121).
No fim, escreva em 5 linhas: valores finais de `SLEEP`, o que os números deram e qualquer coisa que ficou duvidosa.
