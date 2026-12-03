Goal: Rodada 3 do parry do jogador. Conclua TUDO do brief 21 (a rodada 2 parou no meio: script em 21:01 só renderizado, FBX ainda da rodada 1) E dê vida ao braço da espada — o usuário testou no jogo: "melhorou um pouco mas o braço direito tá muito parado".

Files: os mesmos do brief 20/21. Leia .boss/briefs/20-parry-blender.md e 21-parry-correcao.md; eles continuam valendo.

Braço da espada (novo pedido) — contrapeso ativo, como no Elden Ring:
- Parry_01:
  - q0–3 (coil): a mão da espada vem ~6 cm para dentro/frente, acompanhando o peito que torce para a direita.
  - q4–7 (golpe): quando o tronco gira para a esquerda e o escudo sai, o braço da espada abre para TRÁS e para FORA
    à direita, como contrapeso: mão ~20–25 cm para trás/fora, cotovelo abre ~30° para fora, punho levanta a lâmina
    ~20–30° (ponta para trás-fora e um pouco para cima). Pico 1 q DEPOIS do tronco (q7), com overshoot leve no q8.
  - q9–26: volta amortecida, ~2 q atrás do tronco, com um pequeno balanço de assentamento perto do q18. No q26 ele já
    está na guarda.
- Parry_Land_01:
  - q3–6: contrapeso maior que no whiff, mão ~30 cm para trás.
  - q6–12: o braço emenda direto no RECOLHER para a estocada: cotovelo para trás, punho na cintura, ponta para frente.
  - q12–18: assenta no encaixe com Riposte_01 q0.
- Quebra sucessiva: ombro → cotovelo → punho → lâmina. Cada elo vem 1 quadro depois do anterior.
- A lâmina nunca atravessa a perna, o quadril ou o corpo. Checagem: a distância da lâmina à cápsula das pernas e do
  tronco é maior que 3 cm.
- Ser vivo NÃO pode trazer o tremor de volta. Critério: nenhuma inversão de sinal fora das 2 planejadas (ida e volta)
  por osso, aceleração ≤ 8°/q² no braço direito e nenhum salto de quadro isolado (2ª diferença sem pico solitário).

Done when: igual ao brief 21. Também:
- Exportar os FBX (confira o horário do arquivo).
- Gerar a tira "topo".
- Gerar a tira frente + 3/4 com o braço direito bem visível.
- Imprimir o deslocamento máximo da mão direita em relação à guarda, em cm, nos dois clipes.
