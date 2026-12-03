Goal: Refazer Parry_01 e Parry_Land_01 (jogador, escudo médio) como animação AUTORADA NO BLENDER (rig de controles + chaves Bezier), com muito mais peso e intenção, e com o braço da espada sem tremor.

Contexto
- Hoje os dois clipes saem de ArtSource/ParryRiposte/tools/build_parry.py (procedural: deltas do mocap
  HumanM@AttackShield01 + IK resolvido quadro a quadro). O usuário achou "muito simples" e o braço da espada TREME.
  Causa provável do tremor: build_parry.py arc_clip() recalcula o grip/blade do braço direito a cada quadro a partir
  do giro do peito do mocap (com atraso de 2 q e o termo de contrapeso k) e o IK do braço é resolvido por quadro.
- NÃO reaproveite a lógica de animação antiga (arc_clip, MocapDeltas, KeyClip/Kit, curvas do arco). Ela é a referência
  do que NÃO queremos. Infra neutra pode ser reaproveitada: open_base(), Weapons (anexar espada/escudo), export_clip(),
  setup_render/camera/render_grid/render_strip, FPS=30 (pr_lib.py).
- Rig de controles já aprovado pelo usuário: ArtSource/Caldeira/tools/build_caldeira_rig.py (controles bem orientados,
  helpers H_, Copy Transforms, IK nos braços com Locked Track para torção, bake aplicando cada quadro 2x, ossos sem
  controle recebem chaves, export use_armature_deform_only). Leia-o e ArtSource/Caldeira/tools/anim_caldeira_v2.py.
  Lições: compor FK sobre a pose de guarda real (nunca sobre a T-pose); interpolar rotação de mão pelo caminho curto;
  checar punho, braço atravessando o tronco (dist. ao segmento Spine_01–Neck < 14 cm) e salto angular por quadro.
- Unity: os clipes tocam na camada "Upperbody Override" (máscara Upperbody, acima de "Shield Arm"); pernas não aparecem
  no jogo, mas devem ficar estáveis e plausíveis nos renders. Configuração em
  Assets/Scripts/Combat/Editor/ParryRiposteAnimationSetup.cs (lastFrame 26 e 18, bakeXZ) — NÃO mudar duração.

Files (só estes):
- NOVO ArtSource/ParryRiposte/tools/build_parry_jogador.py (gera os dois clipes do jogador)
- NOVO ArtSource/ParryRiposte/tools/pr_rig.py (rig de controles para o personagem base, adaptado do da Caldeira; não altere nada em ArtSource/Caldeira)
- ArtSource/ParryRiposte/tools/build_parry.py: edição mínima — parar de exportar Parry_01/Parry_Land_01 (comentário apontando para build_parry_jogador.py); Parried_01 continua igual
- SAÍDAS: Assets/Art/Animations/Player/Combat/Parry_01.fbx e Parry_Land_01.fbx (mesmos caminhos; NÃO tocar nos .meta),
  ArtSource/ParryRiposte/Parry_Jogador_v2.blend, ArtSource/ParryRiposte/renders/v2/*.png

Direção da animação (Elden Ring, parry de escudo médio: curto, explosivo, legível, com peso)
Parry_01 (whiff), 30 fps, quadros 0..26, pico no q6 (0,2 s) — a janela lógica 0..0,22 s depende disso.
- q0: pose de guarda IDÊNTICA ao quadro 0 do Parry_01.fbx atual (leia do FBX atual antes de sobrescrever; salve a pose
  em ArtSource/ParryRiposte/tools/guarda_parry.json para o blend de entrada ficar limpo). q26 volta exatamente a ela.
- q0–3 antecipação: escudo recolhe ~8 cm para o peito e desce um pouco, face vira levemente para dentro; peito torce
  ~10° para a direita, ombro esquerdo recua, quadril cai ~2 cm. Rápido.
- q3–6 golpe: explosivo. O escudo varre de frente do corpo para FORA e para o lado esquerdo-frente (~70–80° em torno do
  ombro esquerdo), subindo do peito à altura do ombro; a face gira para fora (desvia uma lâmina que vem pela frente).
  Quebra sucessiva: ombro/clavícula lideram, cotovelo 1 q atrás, punho/face do escudo 1–2 q atrás. Tronco gira ~25–30°
  para a esquerda e inclina para dentro do golpe; cabeça fica no alvo (pescoço contra-gira). Cotovelo nunca trava reto.
- q6–9: overshoot de ~5° e hold tenso (deriva de 1–2 cm, nunca congelado).
- q9–26 recuperação: ease-out com peso; o escudo volta por um arco levemente para baixo (não em linha reta), tronco
  desenrola ~2 q atrás do ombro; pequeno assentamento ~q22; q26 = guarda.
- Braço da ESPADA: cadeia limpa, chaves esparsas (q0, ~q4, ~q8, ~q16, q26), Bezier. Fica em guarda e acompanha o peito
  com amortecimento (≤40% do giro), recua ~8 cm em contrapeso no golpe (q4–8), lâmina sempre apontando para frente/baixo,
  punho travado. ZERO ruído: nada de valores derivados do mocap por quadro.
Parry_Land_01 (acerto), quadros 0..18, contato no q5 (0,17 s); começa quando o parry acerta (Parried_01 do inimigo
começa no mesmo instante — não mexa nele).
- q0 ≈ pose do Parry_01 novo no q4 (meio do golpe). Até o q5 o escudo empurra de baixo para cima e para fora com mais
  amplitude e violência que o whiff (borda acima do ombro, tronco ~35°, peito projeta um pouco para frente), q5–8
  follow-through.
- q8–18: o braço da espada recolhe para a estocada (cotovelo atrás, mão perto da cintura direita, lâmina apontando para
  frente na altura do peito do inimigo) e o escudo abre baixo à frente-esquerda. A pose do q18 deve ficar perto do
  quadro 0 do Riposte_01.fbx (meça e imprima a diferença angular por osso do tronco/braços; alvo < 15°).

Rules
- Blender headless (blender.exe -b --factory-startup --python-exit-code 1 --python ...). Não abra nem opere a Unity.
- Animação = chaves nos CONTROLES do rig com interpolação Bezier (auto-clamped ou handles ajustados), depois bake para
  os ossos deform e export via export_clip(). Nada de pose calculada por quadro.
- Nada de pacote novo. Não toque em Parried_01.fbx, Riposte*, em ArtSource/Caldeira, nos .meta nem em Assets fora dos 2 FBX.
- Comentários e prints em português. Sem git add/commit.

Done when (rode e cole os números no fim):
1. build_parry_jogador.py roda sem erro e imprime "BUILD PARRY JOGADOR OK"; os dois FBX são regravados com 27 e 19 quadros.
2. Métrica de tremor, ANTES (FBX atuais, meça antes de sobrescrever) e DEPOIS, para Shoulder_R, Elbow_R, Hand_R,
   Spine_03, Hand_L: velocidade angular máx (°/q) e aceleração máx (2ª diferença, °/q²), além de nº de inversões de
   sinal da velocidade. Critério: braço direito com 2ª diferença ≤ 1,5°/q² e no máximo 2 inversões por osso.
3. Checagens: braço não atravessa o tronco (dist. > 14 cm), escudo não entra na cabeça/peito, pés sem deslizar >1 cm.
4. Renders em ArtSource/ParryRiposte/renders/v2/: folha com TODOS os quadros (câmera frente-3/4 e topo) de cada clipe,
   e tira com câmera frente + 3/4 nos quadros-chave (Parry_01: 0,3,5,6,8,12,20,26; Parry_Land_01: 0,3,5,7,10,14,18).
5. Relatório curto: o que mudou, números do item 2 e 3, caminhos dos renders.
