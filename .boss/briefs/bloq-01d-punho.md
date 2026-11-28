Goal: Quarta passada no BlockReactionBuilder: o antebraço não pode atravessar a placa do escudo. Regravar os 5 .anim.

Revisão (render do Claude com os .anim gravados às 15:30 e o escudo preso como no jogo: Weapon_Medium_Shield_01 filho do slot LeftHandWeaponSlot, local zero): em Heavy e Colossal, frames 2–6, o punho e a braçadeira do antebraço esquerdo aparecem ATRAVÉS da face do escudo (vista frontal e 3/4). Frame 0 limpo. Causa: o escudo é rígido com a MÃO, mas na vida real ele é rígido com o ANTEBRAÇO (alças). O solver dobra o punho até ~21° para manter a face do escudo para frente; o antebraço (25 cm) gira 21° em relação à placa e a atravessa.

Files (só estes): ArtSource/Block/tools/BlockReactionBuilder.cs; Assets/Art/Animations/Player/Shield/Block_{Ping,Light,Medium,Heavy,Colossal}_01.anim (+ .meta); .boss/renders/bloq-*.png; .boss/bloq/relatorio.txt. Tudo dos briefs bloq-01, 01b e 01c continua valendo (alvo no espaço do root 75/25, recuo A/R com e(t), amortecimento da torção, correção de colisão sem antecipação, critérios), EXCETO o punho.

Mudança:
1) Punho TRAVADO: os músculos "Left Hand Down-Up" e "Left Hand In-Out" ficam no valor do Shield_Guard_L em todos os frames (desvio ≤ 0,02). Toda a orientação do escudo sai de ombro + cotovelo + torção do antebraço ("Left Forearm Twist In-Out", e "Left Arm Twist In-Out").
2) Como com punho travado sobram 5 graus de liberdade para 6 restrições: priorize (a) posição do centro do escudo e (b) a NORMAL da face (para frente); o giro do escudo no próprio plano (roll) fica livre. Implementação sugerida: para cada frame, varra o ângulo de swivel do cotovelo (rotação do cotovelo em torno do eixo ombro→mão) de -60° a +60° em passos de 1°, com IK2 para a posição; para cada swivel, ajuste a torção do antebraço que melhor alinha a normal; escolha o swivel de menor erro de normal; depois suavize swivel e torção no tempo (média de 3 frames) e re-resolva.
3) Critério novo, medido na MALHA (SkinnedMeshRenderer.BakeMesh de todas as peças do braço/mão/braçadeira esquerdos do Player.prefab, com o escudo preso no slot como no jogo): nenhum vértice do braço esquerdo pode ficar à frente do plano da face do escudo dentro do contorno do escudo (tolerância 3 mm), em nenhum frame. Relate a contagem por clipe (tem que ser 0) e o frame pior. Faça a mesma medição no frame 0 para confirmar que a guarda é limpa (referência).
4) Os critérios da 01c continuam (normal ≤ 25°, lateral ≤ 0,12 m, penetração no corpo ≤ -0,01, cabeça ≥ 0,06, alcance, averageSpeed, braço no frame 0 = Shield_Guard_L). Se para fechar a normal ≤ 25° for preciso, aumente o acompanhamento do tronco de 25% para até 40% naquele clipe e relate.
Se algum clipe não fechar todos os critérios, NÃO grave aquele clipe; relate números e frames.

Renders: mesmo layout da 01c (3 linhas, 8 colunas), mas monte o escudo do jeito do jogo (prefab Weapon_Medium_Shield_01 filho do slot LeftHandWeaponSlot, localPosition/Rotation zero, escala 1) e a espada Weapon_Straight_Sword_01 no slot RightHand — não posicione o escudo por matriz própria.

Done when: `Run("save", ...)` sem exceção; .anim regravados; relatório com os números (inclusive a contagem de vértices = 0 em todos os clipes); 5 PNGs.

Rules: árvore git suja de outras tarefas — não toque fora dos Files; não rode git que altere estado. Comentários em português.
