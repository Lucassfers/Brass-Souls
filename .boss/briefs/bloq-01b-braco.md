Goal: Corrigir o braço do escudo nas 5 reações (BlockReactionBuilder) e gravar os .anim. Revisão dos renders da rodada anterior:
- Light/Medium/Heavy: copiar o deslocamento da mão do Nephilite faz o escudo GIRAR PARA FORA e abrir o peito no impacto (frames 2–5). Isso é o movimento da espada de mão esquerda sendo empurrada para o lado; num escudo preso no antebraço, lê como guarda quebrada. No Elden Ring a face do escudo continua virada para o atacante: o golpe empurra o escudo PARA TRÁS, contra o corpo, com o topo inclinando um pouco para trás, e o corpo absorve (isso o Nephilite já faz no tronco/pernas/root).
- Colossal: penetração de ~14 cm independente do ganho = é o corpo agachando/curvando contra o escudo, não o delta do braço.

Files (só estes): ArtSource/Block/tools/BlockReactionBuilder.cs; Assets/Art/Animations/Player/Shield/Block_{Ping,Light,Medium,Heavy,Colossal}_01.anim (+ .meta); .boss/renders/bloq-*.png; .boss/bloq/relatorio.txt. Mesmas proibições do brief anterior (.boss/briefs/bloq-01-clipes.md), que continua valendo no resto (cópia das curvas do corpo, root, dedos, LeftHandT/Q removidas, settings, IK2/SetHandRot, sem Play Mode).

Novo método do braço (substitui o passo 2a/2b e o "ganho"):
1) Base: a mão do escudo fica FIXA no espaço do UpperChest na pose da guarda (G, medida no frame 0 com o Shield_Guard_L por cima). Ou seja, o escudo acompanha o tronco do Nephilite.
2) Recuo por cima da base, no espaço da guarda (+X direita, +Y cima, +Z frente do personagem no frame 0, expresso no peito):
   deslocamento(t) = e(t) * (0, +0.25*A, -A) e rotação(t) = topo do escudo inclinando para trás e(t) * R graus (eixo = X da guarda), mais um leve giro para dentro e(t) * 0.3*R (eixo Y), para a face do escudo NUNCA virar para fora.
   A e R por intensidade: Ping A=0.035 m R=4°; Light A=0.06 R=6°; Medium A=0.09 R=9°; Heavy A=0.12 R=12°; Colossal A=0.15 R=15°.
3) Envelope e(t) com o timing do próprio Nephilite (para ficar em sincronia com o corpo): m(t) = |dPos(t)| da mão do Nephilite no espaço do UpperChest (o que você já mede), normalizado por max(m). Pico do e(t) no frame do pico de m(t). Forma: subida até 1 nos frames até o pico (curva ease-out: rápida, é um tranco), e depois do pico use m(t)/max(m) suavizado (média móvel de 3 frames), forçando e=0 nos 2 últimos frames. Se o pico de m(t) cair depois do frame 4, use o frame 3 como pico (o tranco tem que ser imediato).
4) Colisão (todos os clipes): por frame, se BodyPenetration > -0.01 m (folga mínima de 1 cm) ou distância à cabeça < 0.06 m, desloque o alvo da mão para FRENTE (+Z da guarda) e, se precisar, para cima, em passos de 5 mm até liberar. Depois suavize essa correção no tempo (máximo móvel de ±3 frames seguido de média de 5 frames) para não haver salto. Relate a correção máxima por clipe.
5) Pulso: dobra do punho ≤ 22° (o resto vai no cotovelo/ombro pelo IK2).

Renders (substitua os anteriores): câmera mais perto — o personagem ocupa ~75% da altura do quadro, câmera acompanhando o root (o deslize aparece pela grade do chão). Por clipe, `.boss/renders/bloq-<intensidade>.png` com 8 colunas: frames 0,1,2,3,4,6, meio da recuperação, último; linha 1 = 3/4 frontal-esquerdo (vê a face do escudo), linha 2 = lateral pela esquerda. Remova o bloq-src-colossal.png antigo só se gerar outro; não é mais necessário.

Done when: os 5 .anim gravados com `Run("save", ...)` sem exceção; relatório com, por clipe: frame de pico do e(t), deslocamento máximo do escudo no espaço da guarda (deve ser para trás, com X pequeno), ângulo máximo entre a normal da face do escudo e a da guarda (≤ R + 5°), correção de colisão máxima, penetração máxima (≤ -0.01), distância mínima à cabeça (≥ 0.06), continuidade do início/fim (só relatar; não bloqueia), averageSpeed do asset gravado = origem (±2%); 5 PNGs.

Rules: árvore git suja de outras tarefas — não toque fora dos Files; não rode git que altere estado. Comentários em português.
