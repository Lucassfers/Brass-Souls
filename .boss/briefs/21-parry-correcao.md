Goal: Rodada 2 do parry do jogador (build_parry_jogador.py / pr_rig.py). O tremor foi resolvido; agora a ATUAÇÃO ainda está simples — o corpo quase não participa e o escudo abre de lado "como uma porta".

Files: os mesmos do brief 20 (build_parry_jogador.py, pr_rig.py, guarda_parry.json, os 2 FBX, Parry_Jogador_v2.blend, renders/v2/). Nada mais.

Revisão dos renders v2 (chaves_Parry_01.png / chaves_Parry_Land_01.png):
1. Tronco parado: na vista de frente o peito continua de frente para a câmera no pico. A máscara Upperbody da Unity INCLUI
   Body (coluna) e Head, então o giro do tronco aparece no jogo. Pico do Parry_01: coluna (Spine_01..03 somadas) ~30°
   para a esquerda + leve inclinação lateral para dentro do golpe; ombro esquerdo vai para frente e para fora; cabeça
   contra-gira e fica no alvo. Tem que ser legível na vista FRENTE.
2. Antecipação invisível (q0 vs q3 quase iguais). q2–3: escudo colado ao peito, ombros levemente erguidos/encolhidos,
   peito ~12° para a direita (o coil). Contraste claro com o pico.
3. Trajetória/face errada: hoje o escudo gira ~90° e fica de quina para a câmera frente (q6–q12), braço reto na
   horizontal. Queremos uma varrida DIAGONAL de baixo-centro para cima-fora-esquerda, terminando com a face voltada
   para frente-esquerda (~40–50° da frente), borda superior um pouco inclinada para fora, escudo na altura do
   ombro/cabeça. Cotovelo dobrado 20–30° no pico (nunca reto).
4. Hold longo demais: q12 ainda está no pico. Pico q6, overshoot q7, começa a voltar no q9; no q14 já está a meio caminho.
5. Parry_Land_01 q5–q7: o escudo fica de quina, com a mão no topo, parecendo um remo. Corrija: empurrão para CIMA e
   para fora com a face voltada para frente-cima (desvia a arma do inimigo para cima), cotovelo ~30°, tronco ~35°
   esquerda e subindo (peito estufa). Mais violento que o whiff: chegada no q5 com overshoot no q6–7.
   Braço da espada: mantenha o encaixe com Riposte_01 q0 no fim, mas entre q6–q12 ele deve RECOLHER (cotovelo para
   trás, punho na cintura) antes de assentar — hoje só balança a lâmina para frente.
6. Mantenha tudo que passou: tremor do braço direito (2ª dif. ≤ 1,5°/q², ≤ 2 inversões), distância braço–tronco > 14 cm,
   escudo sem entrar no peito/cabeça, pés < 1 cm, guarda exata em q0/q26, quadros 27/19, pico q6 / contato q5.

Rules: as do brief 20 (Blender headless, chaves Bezier nos controles, não abrir a Unity, sem git add/commit, não tocar
nas alterações preexistentes do usuário).

Done when: rebuild OK; mesmas métricas/checagens do brief 20 impressas; renders v2 regravados; e ADICIONE uma tira
"topo" (câmera de cima) nos quadros-chave dos dois clipes, para ver o giro do tronco e a trajetória. Relatório curto.
