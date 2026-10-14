# Ajustes de giro e colisao — 2026-10-07

Branch: `feat/IA`. Unity: `6000.0.70f1`.

## Causas verificadas

- O prefab `Enemy.prefab` tinha `CharacterAnimatorManager`, em vez de `AICharacterAnimatorManager`. Com Apply Root Motion ativo no Animator, o movimento nao passava pelo OnAnimatorMove especifico da IA/CharacterController.
- O clip Turn45 dura 3,65 s; Turn90, 1,033 s; Turn180, 1,617 s. Todos os estados usavam velocidade 1.
- A selecao existente usa a animacao de 180 graus para angulos acima de 110 graus. Aplicar todo o giro do clip podia ultrapassar a direcao real do alvo.
- A camada Character (6), das capsulas de locomocao, colidia com Damagebla Character (7), dos ossos animados. Assim, os membros de um personagem podiam deslocar o corpo do outro durante um rolamento.
- O codigo antigo de root motion da IA tambem movia as copias remotas, alem da interpolacao da posicao/rotacao recebida pela rede.

## Arquivos alterados

| Arquivo | Alteracao |
| --- | --- |
| `Assets/Scripts/Character/AI Character/AICharacterAnimatorManager.cs` | Giro limitado ao alvo, reconhecimento dos estados Pivot durante a transicao, root motion horizontal pelo CharacterController e movimento somente no dono. Idle nao desloca a capsula. |
| `Assets/Scripts/Character/AI Character/AICharacterLocomotionManager.cs` | Rotacao de perseguicao a 360 graus/s pela direcao desejada do NavMesh, respeitando bloqueios de acao e rotacao. |
| `Assets/Scripts/Character/AI Character/AICharacterManager.cs` | Aguarda a saida do giro antes de retomar os estados da IA. |
| `Assets/Scripts/Character/AI Character/States/CombatStanceState.cs` | Retorna assim que inicia um giro, impedindo iniciar navegacao/ataque no mesmo Tick. |
| `Assets/Scripts/Character/CharacterLocomotionManager.cs` | Aplica gravidade/movimento somente no dono; mantem a verificacao de chao nas copias. |
| `Assets/Scripts/Character/Player/PlayerAnimatorManager.cs` | Root motion somente no dono; desconsidera deslocamento vertical do clip durante acoes no chao. |
| `Assets/Data/Animator Controllers/Enemy.controller` | Velocidades e tag Pivot nos seis estados Turn. |
| `Assets/Prefabs/Enemy.prefab` | Troca a referencia de script do componente de animacao para AICharacterAnimatorManager, preservando o ID e os campos herdados. |
| `ProjectSettings/DynamicsManager.asset` | Desativa somente Character x Damagebla Character. |
| `Docs/ai-rotation-collision-2026-10-07.md` | Este registro de verificacao, ajuste e reversao. |

## Valores anteriores e novos

| Configuracao | Antes | Agora |
| --- | --- | --- |
| Turn_Left_45 / Turn_Right_45 — Speed | 1 | 5 |
| Turn_Left_90 / Turn_Right_90 — Speed | 1 | 1,75 |
| Turn_Left_180 / Turn_Right_180 — Speed | 1 | 2 |
| Tag dos seis estados Turn | vazia | Pivot |
| Giro durante perseguicao | rotacao do agente, configurado em 120 graus/s | Pursuit Rotation Speed = 360 graus/s |
| Compensacao de rotacao perdida no blend | nao existia | Pivot Rotation Scale = 1,25, sempre limitada pelo alvo |
| Character x Damagebla Character | habilitada | desabilitada |
| Character x Character | habilitada | habilitada |
| Arma (camada 10) x Damagebla Character | habilitada | habilitada |
| Componente de animacao do Enemy | CharacterAnimatorManager | AICharacterAnimatorManager |

As velocidades de andar, correr e sprintar nao foram alteradas. O multiplicador dos estados Turn afeta somente essas animacoes. Os ataques continuam com sua velocidade original.

A limitacao usa o deslocamento angular do clip e Quaternion.RotateTowards. O fator 1,25 compensa a perda de rotacao causada pelas transicoes; o resultado continua limitado pela direcao do alvo. A translacao dos clips de giro e ignorada para que o inimigo gire parado.

A colisao entre as capsulas principais continua ativa: o jogador pode deslizar ao redor do inimigo, mas o teste confirmou que nao atravessa a distancia de bloqueio dos corpos. As armas continuam colidindo com os ossos de dano.

## Como ajustar e voltar ao anterior

Os trechos antigos dos scripts foram preservados em comentarios marcados `ANTES - GIRO/COLISAO (2026-10-07)`. Blocos que foram somente adicionados estao identificados com `NOVO - GIRO/COLISAO (2026-10-07)`, incluindo a indicacao de como retirar a guarda adicionada.

- No componente AICharacterLocomotionManager do inimigo: ajuste **Pursuit Rotation Speed** para o giro em perseguicao.
- No Animator Enemy: ajuste **Speed** de cada estado Turn para a duracao da animacao. Preserve a tag **Pivot** enquanto usar a implementacao nova.
- No AICharacterAnimatorManager: **Pivot Rotation Scale** ajusta a compensacao do blend; nao muda a velocidade de andar.
- Para restaurar um metodo antigo, remova primeiro a implementacao nova correspondente e entao descomente a antiga, evitando dois metodos com a mesma assinatura.
- As mudancas em scripts e na tag Pivot trabalham juntas. Para reverter o conjunto, restaure tambem os valores da tabela e retire os blocos adicionados indicados nos scripts.
- No prefab, a referencia antiga do script era GUID `4adc5381b38d36b41a5959c1c407de78`; a nova e `19332dc206210634da3eba7a49a7403d`. O componente continua no mesmo fileID.
- A matriz fica em Project Settings > Physics > Layer Collision Matrix. Para restaurar essa mudanca, marque novamente Character x Damagebla Character.

## Verificacao executada

Compilacao pela Unity concluida sem erros. `git diff --check` passou nos arquivos desta tarefa. Prefabs Player, Enemy e Weapon_Straight_Sword_01 sem scripts ausentes. Somente o par 6 x 7 foi desabilitado na matriz; a colisao arma x dano permanece habilitada.

Testes locais em Play Mode com prefabs reais, um host de teste em localhost:18777, piso temporario e avanco manual do Animator. Os gerenciadores de gameplay/input foram suspensos no ensaio para controlar as posicoes e isolar o giro/contato. Os objetos de teste desapareceram ao sair do Play Mode; a cena original nao foi salva nem alterada.

- 27 casos: alvos a +45, -45, +90, -90, +120, -120, +170, -170 e 180 graus, com passos de 30, 60 e 120 fps.
- Erro angular final medido: zero em todos os casos. Maior excesso numerico acumulado: 0,00013 grau.
- Giro de 180 graus: chegou a menos de 10 graus do alvo em 0,675–0,700 s. Terminou a transicao em aproximadamente 0,94–0,97 s.
- Nenhum deslocamento do corpo durante os giros.
- Rolamento com a colisao antiga dos ossos temporariamente habilitada: empurrou o inimigo 2,845 m no ensaio final. Com a configuracao nova: deslocamento horizontal e elevacao maxima do inimigo iguais a zero; separacao minima entre centros das capsulas de aproximadamente 0,5005 m.
- Perda do alvo durante o giro: parou de girar sem excecao.
- Ramo remoto testado simulando IsOwner=false no personagem: root motion e gravidade nao alteraram a pose. Esse ensaio verifica as guardas de autoridade; nao substitui uma sessao com dois clientes.
- Host ainda ativo no encerramento do ensaio; Console sem erros nessa execucao final.

A porta padrao 7777 estava ocupada durante a verificacao. Por isso, o ensaio isolado usou 18777 somente em memoria, durante Play Mode. A configuracao de rede do projeto foi preservada. O Console do fluxo normal ainda registrou falha de bind da porta 7777 e ausencia do jogador local; isso e separado dos ajustes de giro/colisao e pode impedir iniciar o teste manual ate liberar a porta.

O salto grande relatado nao foi reproduzido nesse piso plano: a elevacao maxima no ensaio com colisao antiga foi 0,00645 m. A colisao nova eliminou a elevacao medida. Rolamentos junto de declives/degraus ainda devem ser avaliados na fase real.

## Teste manual na Unity

1. Inicie o jogo pelo fluxo normal e fique atras do inimigo, depois a 45/90 graus de cada lado. Confira a resposta, o alinhamento final e o movimento dos pes.
2. Role repetidamente de frente contra ele e em diagonal. O corpo deve bloquear/desviar o rolamento sem deslocar ou levantar o inimigo.
3. Repita perto de paredes, rampas e degraus. Verifique tambem perseguicao, salto do jogador e ataques acertando os ossos de dano.
4. Repita como host e como cliente remoto para avaliar sincronizacao com latencia real.

A velocidade e a sensacao final de combate podem ser refinadas com esses controles. O teste isolado nao avalia o balanceamento completo dos inimigos nem equivale a reproduzir toda a movimentacao de Elden Ring.

Referencia de API consultada: [Character Controller — Unity](https://docs.unity.cn/6000.2/Documentation/Manual/class-CharacterController.html). A verificacao e os testes desta tarefa usaram a Unity 6000.0.70f1 instalada no projeto.

## Ajuste posterior: perseguir um player que circula em volta

O usuario relatou que o inimigo repetia giros curtos sem avancar. A validacao inicial de giros com alvos parados nao cobria esse comportamento da maquina de estados.

- Em `PursueTargetState.cs`, o giro parado era solicitado antes de calcular o caminho. Se o alvo continuasse mudando de direcao, outro giro podia ocupar o proximo Tick disponivel. Esse bloco foi preservado em comentario e retirado do fluxo ativo; a perseguicao passa a virar enquanto anda pelo `RotateTowardsAgent` existente.
- Em `CombatStanceState.cs`, o giro parado agora exige que o alvo esteja dentro da distancia de parada do NavMeshAgent. Fora dessa distancia, o Tick pode chegar ao calculo do caminho e iniciar a aproximacao, mesmo se `isMoving` ainda estiver falso. A verificacao de alvo nulo foi antecipada para permitir medir a distancia com seguranca.
- Trechos anteriores identificados com `ANTES - PERSEGUICAO CONTINUA (2026-10-07)`.
- `git diff --check` passou. Neste ajuste posterior, o MCP informou zero sessoes Unity conectadas; ainda precisa recompilar e testar em Play Mode.

Teste de regressao: circule continuamente a 2–4 metros do inimigo e depois se afaste durante um giro. Depois da animacao em andamento, ele deve aproximar enquanto corrige a direcao, sem encadear novos giros parados. Perto o suficiente para parar, o giro parado continua disponivel. Repita tambem perdendo o alvo e durante a recuperacao de um ataque.
