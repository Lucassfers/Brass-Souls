## 1. Game Design
# 1.1 Visão Geral do Projeto
Nome do projeto: Brass Souls

Conceito central: Um RPG de ação ambientado em um universo que funde a fantasia sombria com a estética steampunk, focado na tríade: alma, tecnologia e corrupção.

Tema principal: Almas e tecnologia como as forças motrizes e conflitantes do mundo.

Premissa inicial: Após falhar em proteger seu vilarejo e sua irmã de um ataque brutal, o jogador descobre que a alma dela foi capturada. O que começa como vingança transforma-se em uma jornada de resgate e, por fim, na salvação do próprio mundo.

# 1.2 Mundo e Ambientação
Contexto do mundo: O mundo é movido e assombrado pelo Éter Negro, uma substância volátil que serve como base da sociedade moderna.

Funções do Éter Negro:

Alimentar máquinas: Fonte de energia para a tecnologia steampunk.

Amplificar magia: Catalisador para habilidades arcanas poderosas.

Corromper almas: O efeito colateral sombrio que gera o conflito central.

Estrutura do mundo:

Cidades Avançadas: Metrópoles tecnológicas que utilizam máquinas a vapor integradas a circuitos arcanos.

Regiões Isoladas: Áreas que preservam formas de magia pura, resistindo à dependência tecnológica.

Tom do universo: Fantasia sombria (Dark Fantasy). O clima é de decadência, onde o progresso tecnológico cobra um preço espiritual alto.

# 1.3 Facção de Apoio
Ordem do Vapor Arcano: Grupo de elite vindo de uma metrópole tecnologicamente superior que intervém após a queda do vilarejo inicial.

Características da vila mais avançada: Um centro urbano fortificado com infraestrutura superior à terra natal do protagonista.

Recursos tecnológicos: Equipamentos de ponta que misturam engenharia mecânica com manipulação de Éter.

Papel da facção no mundo: Atuam como mentores e suporte logístico, oferecendo o conhecimento necessário para enfrentar a ameaça dos goblins.

# 1.4 Importância para o Gameplay
Vila principal como lobby: Serve como o hub central seguro para o jogador entre as missões.

Upgrades: Melhoria de atributos e equipamentos básicos.

Novas habilidades: Árvore de progressão baseada em tecnologia e Éter.

Novas armaduras: Equipamentos com resistências específicas e estética steampunk.

Habilidades híbridas: Sistemas que permitem o uso combinado de armas mecânicas com infusões mágicas.

# 1.5 Estado Atual do Projeto
O que já está definido: Nome, conceito central, substância principal (Éter Negro), ambientação, protagonista, vilão principal e estrutura narrativa inicial.

Elementos-base consolidados: * Sistemas básicos de gameplay (3 sistemas já implementados em código).

Lore da facção de apoio (Ordem do Vapor Arcano).

Motivações e arcos do personagem.

## 2. Narrativa
# 2.1 Protagonista
Nome do protagonista: A definir (referido como "O Jogador").

Papel na história: Sobrevivente de um massacre e catalisador da resistência contra a corrupção do Éter Negro.

Motivação inicial: Sobrevivência e luto imediato pela destruição de seu lar.

Evolução da motivação:

Vingança: Ódio direto contra o Chefe Goblin.

Resgate: Busca pela alma da irmã após descobrir que ela não morreu.

Salvação: Impedir o vilão principal e evitar o colapso total do mundo.

# 2.2 Premissa Narrativa
O Incidente: O vilarejo é devastado por goblins.

A Falha: O protagonista luta bravamente, mas é incapaz de impedir o sequestro espiritual de sua irmã.

A Revelação: A morte era uma ilusão; as almas dos habitantes não foram extintas, mas colhidas como combustível ou troféus.

# 2.3 Evento Inicial da História
Ataque dos goblins: Uma invasão súbita e violenta que serve como tutorial de combate.

Resistência: O jogador enfrenta ondas de inimigos, sentindo a progressiva perda de controle da situação.

O Incêndio: A vila é reduzida a cinzas, simbolizando a perda do passado do herói.

A Fuga: O protagonista sobrevive por um erro de julgamento dos inimigos, que o deixam para trás acreditando que ele pereceria nas chamas.

# 2.4 Ponto de Virada
Intervenção: A chegada da Ordem do Vapor Arcano logo após o ataque.

Novo Horizonte: O contato com a tecnologia avançada mostra ao protagonista que ele é primitivo demais para vencer sozinho.

Esperança: A descoberta científica/arcana de que almas capturadas podem ser recuperadas, mudando o foco de "enterrar os mortos" para "resgatar os vivos".

# 2.5 Objetivo Narrativo Atual
Localizar e salvar a irmã.

Libertar os moradores capturados para reconstruir sua comunidade.

Executar sua vingança contra os goblins e descobrir quem está por trás do comando dessas criaturas.
 Resumo Geral do Projeto

Brass Souls é um jogo ambientado em um universo steampunk de fantasia sombria, onde uma substância chamada Éter Negro movimenta máquinas, cria diferentes tipos de magia e corrompe almas. O protagonista, tem sua vida destruída quando goblins atacam seu vilarejo. Durante o massacre, ele luta o máximo que consegue, mas a vila é incendiada, seus moradores são capturados e a alma de sua irmã é levada.
O protagonista consegue sobreviver e fugir, sendo deixado para trás apenas porque os goblins acreditam que ele morreu no ataque. Após a destruição, ele entra em contato com um grupo vindo de uma vila mais avançada, com mais tecnologia e equipamentos. A partir desse momento, passa a ter acesso a uma nova realidade e inicia sua trajetória de fortalecimento, com o objetivo de se vingar dos goblins.


## 3. Documentação Técnica / Funcionalidades
# 3.1. Sistema de Movimentação - Básico

Física de Movimento: Utilização de vetores de força para aceleração e frenagem, evitando paradas instantâneas para garantir um "slide" e inércia realistas.

# 3.2. Estrutura de Modelagem e Colisores
Padronização dos ativos para garantir consistência técnica entre os gêneros e a interação precisa com o cenário.

Modelos de Corpo Humano (Masculino/Feminino)
Rigging Unificado: Ambos os modelos irão compartilhar a mesma estrutura de ossos (Skeleton Hierarchy), permitindo o reaproveitamento de animações de combate, interação e locomoção.

Colisores: Dimensões de colisão padronizadas para evitar que um modelo tenha vantagem tática (hitbox menor) ou apresente erros de colisão em passagens estreitas.

# 3.3. Controle e Comportamento de Câmera
Lógica de processamento e comportamento da visão do jogador em relação ao personagem e ao mundo.
Visão em Terceira pessoa: Câmera atrelada a um Spring Arm (braço elástico virtual) que suaviza a perseguição do movimento, evitando trepidações bruscas.