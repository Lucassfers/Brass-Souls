Goal: Terceira passada no BlockReactionBuilder: o escudo tem que ficar ENTRE o inimigo e o player o tempo todo (face para frente, de pé), com o corpo absorvendo o golpe atrás dele — como no Elden Ring. Regravar os 5 .anim.

Revisão dos renders da 01b (.boss/renders/bloq-heavy.png e bloq-colossal.png):
- Heavy, frames 2–6: o tronco do Nephilite inclina para trás e torce; com o escudo travado no UpperChest, o escudo deita ~45° para trás por cima do capacete e gira no próprio plano.
- Colossal, frames 2–6: o tronco torce para a direita; o escudo vai junto para o lado esquerdo, de quina para a câmera frontal, e o peito fica exposto. Lê como guarda quebrada. Reprovado.
- Heavy/Colossal: continuidade do início piorou (0,208 / 0,248) porque a suavização da correção de colisão começa antes do impacto (frame 0 já não é a guarda).

Files (só estes): ArtSource/Block/tools/BlockReactionBuilder.cs; Assets/Art/Animations/Player/Shield/Block_{Ping,Light,Medium,Heavy,Colossal}_01.anim (+ .meta); .boss/renders/bloq-*.png; .boss/bloq/relatorio.txt. O resto dos briefs bloq-01 e bloq-01b continua valendo (cópia das curvas, root, dedos, envelope e(t), A/R, IK2/SetHandRot, punho ≤ 22°, sem Play Mode).

Mudanças:
1) Alvo do escudo no espaço do ROOT do personagem no frame t (posição/yaw do root com root motion), não mais no UpperChest:
   - Rotação: Slerp(rotação da guarda no espaço do root [frame 0], rotação que teria se fosse rígida ao UpperChest, 0.25), depois a inclinação do recuo (R) por cima. Ou seja, 75% do tempo "de pé e virado para frente", 25% acompanhando o tronco.
   - Posição: posição da guarda no espaço do root [frame 0] + translação do UpperChest desde o frame 0 (no espaço do root; só translação) + 25% do efeito da rotação do peito sobre o offset + recuo (para trás e um pouco para cima, no espaço do root) + correção de colisão.
   - Alcance: se o alvo passar de 0,97 do comprimento do braço a partir do ombro, puxe-o em direção ao ombro; relate em quantos frames isso aconteceu.
2) Amortecer a torção do tronco só em Medium/Heavy/Colossal: músculos "Spine Twist Left-Right", "Chest Twist Left-Right", "UpperChest Twist Left-Right", "Spine Left-Right", "Chest Left-Right", "UpperChest Left-Right": v' = v0 + k*(v - v0), v0 = valor no frame 0 desse clipe, k = 0.8 / 0.6 / 0.5. Relate a torção máxima do peito em relação ao root antes e depois (graus).
3) Correção de colisão: exatamente 0 no frame 0, rampa até o valor necessário no frame 2 (durante o tranco) e só depois a suavização (sem antecipação para trás no tempo além do frame 2). Músculos do braço no frame 0 = Shield_Guard_L (diferença ≤ 0,02).

Critérios (todos os clipes, todos os frames; relatório por clipe):
- Ângulo entre a normal da face do escudo (horizontal) e o forward do root ≤ 25°.
- Centro do escudo: |deslocamento lateral em relação ao frame 0, no espaço do root| ≤ 0,12 m (continua cobrindo o corpo).
- Penetração ≤ -0,01 m; distância à cabeça ≥ 0,06 m; punho ≤ 22°.
- Continuidade: braço no frame 0 ≤ 0,02; corpo no início/fim só relatar.
- averageSpeed do asset gravado = origem (±2%).
Se algum critério não fechar em um clipe, NÃO grave aquele clipe; relate os números e os frames onde falha.

Renders: mesmo layout da 01b (8 colunas: 0,1,2,3,4,6, meio da recuperação, último; linha 1 = 3/4 frontal-esquerdo, linha 2 = lateral esquerda; personagem grande no quadro). Adicione uma 3ª linha: vista FRONTAL pura (câmera no forward do root, olhando para o player) — é a vista do inimigo; nela o escudo deve cobrir o tronco em todos os frames.

Done when: `Run("save", ...)` sem exceção; os 5 .anim regravados (ou relatório dizendo qual falhou e por quê); relatório com os números acima; 5 PNGs.

Rules: árvore git suja de outras tarefas — não toque fora dos Files; não rode git que altere estado. Comentários em português.
