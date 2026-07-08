# Brass Souls — Game Design Document

## 1. Visão Geral do Projeto

**Nome do jogo:** Brass Souls

**Gênero:** RPG de ação em terceira pessoa, com inspiração soulslike.

**Estilo:** Fantasia sombria com estética steampunk.

**Engine:** Unity.

**Linguagem:** C#.

Brass Souls é um RPG de ação em terceira pessoa ambientado em um mundo de fantasia sombria com estética steampunk. O jogo gira em torno do Éter Negro, uma substância capaz de alimentar máquinas, amplificar magia e corromper almas.

O jogador controla um sobrevivente de um vilarejo destruído por goblins. Após o ataque, ele descobre que a alma de sua irmã foi capturada, iniciando uma jornada de vingança, resgate e descoberta de uma ameaça maior.

O projeto está atualmente em fase de protótipo jogável, com foco na criação dos sistemas principais de movimentação, câmera, vida, estamina, dano, morte, interface, salvamento e estrutura inicial de cooperação online.

---

## 2. Narrativa e Ambientação

O mundo de Brass Souls é movido pelo Éter Negro, uma substância instável usada como fonte de energia para máquinas, catalisador de magia e recurso tecnológico. Apesar de seu valor, o Éter Negro possui um efeito perigoso: a corrupção e o roubo de almas.

A história começa com o ataque de goblins ao vilarejo do protagonista. Durante o massacre, a vila é incendiada, seus moradores são capturados e a alma da irmã do protagonista é levada. O protagonista sobrevive e passa a buscar vingança contra os goblins, mas descobre que o ataque faz parte de uma ameaça maior.

Os goblins não agem sozinhos. Eles são controlados por um inimigo principal que possui domínio sobre o Éter Negro. Por meio dessa matéria, esse chefe consegue manipular, corromper e roubar almas, usando os goblins como força de ataque para capturar vítimas e alimentar seus próprios objetivos.

Com o avanço da jornada, o objetivo deixa de ser apenas vingança e passa a envolver o resgate das almas capturadas, a derrota do inimigo que controla os goblins e a salvação do mundo contra a corrupção do Éter Negro.

### Protagonista

**Nome:** A definir.

**Papel:** Sobrevivente de um massacre e futuro símbolo de resistência contra a corrupção do Éter Negro.

**Motivação inicial:** Sobreviver e vingar a destruição de seu vilarejo.

**Motivação principal:** Resgatar a alma de sua irmã.

**Evolução narrativa:** O protagonista começa movido por raiva e perda. Com o avanço da jornada, ele entende que o ataque ao vilarejo faz parte de uma ameaça muito maior. Sua motivação deixa de ser apenas vingança e passa a envolver a salvação das almas capturadas e a proteção do mundo contra a corrupção.

### Facção de Apoio

**Nome:** Ordem do Vapor Arcano.

A Ordem do Vapor Arcano é uma facção vinda de uma cidade tecnologicamente mais avançada. Ela mistura engenharia mecânica, máquinas a vapor e manipulação do Éter. Após a destruição do vilarejo, essa facção oferece suporte ao protagonista, funcionando como uma ponte para melhorias, equipamentos, conhecimento e avanço narrativo.

### NPCs Planejados

**Ferreira:** NPC responsável por forja, melhoria e manutenção de equipamentos.

**Mercador:** NPC responsável pela venda de itens, equipamentos e recursos.

---

## 3. Público-Alvo e Plataformas

Brass Souls é voltado para jogadores que gostam de:

* RPGs de ação;
* Combate em terceira pessoa;
* Jogos com inspiração soulslike;
* Fantasia sombria;
* Estética steampunk;
* Exploração;
* Progressão de personagem;
* Gerenciamento de vida, estamina e risco;
* Experiências desafiadoras.

A plataforma principal planejada é **PC**.

O projeto utiliza Unity e controles baseados em teclado e mouse. Futuramente, o jogo poderá receber suporte para controle.

---

## 4. Produção e Estado Atual

O projeto está em fase de protótipo. A produção atual tem como foco construir uma base funcional antes da implementação completa de combate, inimigos, fases, equipamentos e progressão avançada.

### Sistemas já implementados ou estruturados

* Movimentação em terceira pessoa;
* Movimento baseado na câmera;
* Controle de câmera;
* Colisão de câmera;
* Suavização da câmera;
* Vida e estamina;
* Cálculo de vida por vitalidade;
* Cálculo de estamina por resistência;
* Consumo e regeneração de estamina;
* Corrida;
* Pulo;
* Rolamento;
* Backstep;
* Detecção de chão;
* Controle de queda livre;
* Sistema de dano;
* Dano de vida;
* Dano de estamina;
* Tipos de dano;
* Colisor de dano;
* Estrutura inicial de poise;
* HUD de vida e estamina;
* Tela de morte;
* Menu inicial;
* Sistema de novo jogo;
* Menu de carregamento;
* Salvamento em JSON;
* Múltiplos slots de save;
* Controle de inputs por cena;
* Sistema de animações de ação;
* Reset de estados de animação;
* Estrutura inicial de áudio;
* Base de coop/multiplayer com Unity Netcode.

### Ferramentas utilizadas

**Engine:** Unity

**Linguagem:** C#

**Sistema de input:** Unity Input System

**Sistema de rede:** Unity Netcode

**Sistema de salvamento:** Arquivos JSON

**Controle de personagem:** CharacterController

**Câmera:** Terceira pessoa com suavização e colisão

---

## 5. Jogabilidade — OCR e 3Cs

### OCR — Objetivo, Conflito e Recompensa

**Objetivo:**

O jogador deve sobreviver, evoluir, enfrentar inimigos, recuperar almas capturadas e avançar na jornada para resgatar sua irmã.

**Conflito:**

O conflito principal vem dos goblins, da corrupção causada pelo Éter Negro, do inimigo que controla as almas e das limitações do jogador. Vida e estamina são recursos essenciais, e o uso errado deles pode causar morte.

**Recompensa:**

As recompensas planejadas incluem avanço narrativo, recuperação de almas, novos equipamentos, melhoria de atributos, novas habilidades e acesso a novas áreas.

### Character — Personagem

O personagem é controlado em terceira pessoa e possui ações básicas de locomoção e sobrevivência:

* Andar;
* Correr;
* Pular;
* Rolar;
* Executar backstep;
* Receber dano;
* Perder vida;
* Consumir estamina;
* Regenerar estamina;
* Morrer;
* Ser salvo e carregado por meio do sistema de save.

A movimentação é baseada na direção da câmera, permitindo que o jogador se mova de forma intuitiva em relação ao ponto de vista.

### Camera — Câmera

A câmera acompanha o personagem em terceira pessoa, com rotação horizontal e vertical controlada pelo mouse. Ela possui suavização, limites de rotação vertical e colisão com o cenário.

Quando há um obstáculo entre a câmera e o personagem, ela ajusta sua posição para evitar atravessar objetos e manter a visibilidade do jogador.

### Controls — Controles

Os controles principais usam teclado e mouse.

Comandos atuais:

* Movimento pelo teclado;
* Mouse para controle de câmera;
* Shift para correr;
* Espaço para rolamento ou backstep;
* Tecla de pulo definida no sistema de input;
* Inputs de gameplay ativados somente na cena principal.

---

## 6. Regras e Estrutura do Jogo

O jogador deve administrar vida e estamina para sobreviver.

A vida representa a resistência física do personagem. Quando chega a zero, o personagem morre e a tela “Você Morreu” é exibida.

A estamina representa a energia usada para ações físicas. Correr, pular, rolar e executar backstep consomem estamina. Esse sistema cria decisões de risco, pois o jogador pode ficar vulnerável se gastar toda a estamina no momento errado.

### Regras de Estamina

* Correr consome estamina continuamente;
* Pular consome estamina;
* Rolar consome estamina;
* Backstep consome estamina;
* Certos danos podem reduzir estamina;
* A estamina regenera após um intervalo sem consumo;
* A regeneração não ocorre enquanto o personagem está executando certas ações.

### Tipos de Dano

O sistema de dano já prevê diferentes tipos:

* Físico;
* Mágico;
* Fogo;
* Elétrico;
* Éter.

Esses tipos de dano permitem expansão futura para resistências, fraquezas, armaduras, magias, inimigos especiais e efeitos elementais.

---

## 7. Fluxo do Jogo

### Fluxo atual

1. O jogador entra no menu inicial;
2. Escolhe iniciar um novo jogo ou carregar um save;
3. Se escolher novo jogo, o sistema procura um slot livre;
4. Se houver slot disponível, um novo personagem é criado;
5. Se todos os slots estiverem ocupados, o jogo mostra um aviso;
6. O jogador entra na cena principal;
7. Os inputs de gameplay são ativados;
8. O jogador controla o personagem em terceira pessoa;
9. O jogador pode andar, correr, pular, rolar e executar backstep;
10. O personagem consome e regenera estamina;
11. O personagem pode receber dano;
12. Ao chegar a zero de vida, a tela de morte aparece;
13. O progresso pode ser salvo e carregado por arquivos JSON.

### Fluxo planejado

1. Menu inicial;
2. Criação ou carregamento de personagem;
3. Tutorial no vilarejo atacado;
4. Derrota narrativa ou fuga;
5. Chegada à vila principal/hub;
6. Interação com NPCs;
7. Melhoria de equipamentos;
8. Exploração de áreas;
9. Combate contra inimigos;
10. Coleta de recursos e almas;
11. Progressão de atributos;
12. Enfrentamento de chefes;
13. Avanço narrativo.

---

## 8. Sistemas Principais do Protótipo

### Movimentação

A movimentação do personagem é feita em terceira pessoa e baseada na direção da câmera. O personagem possui diferentes estados de movimento, incluindo caminhada, corrida, pulo, rolamento e backstep.

### Corrida

Ao pressionar Shift, o personagem corre e consome estamina. A corrida permite atravessar áreas rapidamente, escapar de ameaças ou se reposicionar.

### Pulo

O personagem pode pular, consumindo estamina. Após o salto, a gravidade é aplicada para puxar o personagem de volta ao chão.

### Rolamento

O rolamento é uma ação de esquiva que consome estamina. Ele permite evitar ataques, reposicionar o personagem e reforçar a inspiração soulslike do combate.

### Backstep

Quando o comando de esquiva é pressionado sem direção de movimento, o personagem executa um recuo rápido. Essa ação consome estamina e possui animação própria.

### Câmera

A câmera acompanha o personagem com suavização, rotação controlada pelo mouse, limites verticais e colisão com o cenário.

### Vida e Estamina

A vida máxima é calculada com base no atributo de vitalidade. A estamina máxima é calculada com base no atributo de resistência.

A estamina se regenera automaticamente após um curto período sem consumo, mas essa regeneração pode ser interrompida durante ações específicas.

### Sistema de Dano

O personagem pode receber dano por meio de efeitos e colisores. O dano reduz a vida atual e pode ativar a morte quando a vida chega a zero.

O sistema também possui estrutura para dano de estamina, tipos de dano e poise.

### Colisor de Dano

O colisor de dano detecta quando um personagem é atingido e aplica o efeito de dano correspondente. O sistema registra os alvos já atingidos para evitar dano repetido na mesma ação.

### Tela de Morte

Quando a vida do personagem chega a zero, o jogo exibe a tela “Você Morreu”, com animação visual de aparecimento.

### HUD

O HUD exibe barras de vida e estamina durante a gameplay, permitindo que o jogador acompanhe seus recursos principais em tempo real.

### Save e Load

O jogo possui sistema de múltiplos slots, com suporte para até 10 saves diferentes.

Os dados são salvos em arquivos JSON e incluem:

* Slot do personagem;
* Cena atual;
* Posição no mundo;
* Vida atual;
* Estamina atual;
* Vitalidade;
* Resistência;
* Coordenadas do personagem.

Ao carregar uma partida, o sistema restaura os dados do personagem a partir do arquivo salvo.

### Controle de Inputs por Cena

Os inputs de gameplay são ativados apenas na cena principal. Em menus e outras telas, eles são desativados para evitar conflitos.

### Animações de Ação

O personagem possui um sistema para tocar animações específicas de ação. Algumas animações podem bloquear movimento, bloquear rotação ou permitir deslocamento com root motion.

Após determinadas animações, o sistema reseta estados como ação em execução, root motion, movimento, rotação e pulo.

### Coop / Multiplayer

O projeto possui uma base de coop/multiplayer usando Unity Netcode. Há suporte para iniciar o jogo como host e lógica para conexão como cliente.

O personagem possui variáveis de rede para sincronizar informações como posição, rotação, movimento, animações, vida, estamina, atributos e estado de corrida.

Essa base ainda pode ser expandida futuramente para uma experiência cooperativa completa.

---

## 9. Level Design

### Tutorial

O tutorial planejado ocorre durante o ataque inicial ao vilarejo. Essa escolha une narrativa e gameplay, ensinando o jogador dentro de um momento importante da história.

Durante o tutorial, o jogador aprende:

* Movimentação básica;
* Controle de câmera;
* Corrida;
* Pulo;
* Rolamento;
* Backstep;
* Consumo de estamina;
* Regeneração de estamina;
* Recebimento de dano;
* Morte;
* Uso básico do HUD.

O tutorial deve começar em um ambiente mais aberto e simples para apresentar os comandos, mas sem remover a sensação de perigo. Mesmo sendo uma área inicial, o jogador deve entender que Brass Souls é um jogo difícil, em que erros podem causar morte.

A proposta do tutorial não é facilitar o jogo, mas ensinar como jogar. O jogador deve aprender as ferramentas necessárias para sobreviver, mas ainda precisa demonstrar atenção, paciência e domínio das mecânicas.

### Progressão

A progressão inicial deve seguir esta ordem:

1. Aprender a andar e controlar a câmera;
2. Aprender a correr;
3. Aprender a pular;
4. Aprender a esquivar;
5. Entender o uso da estamina;
6. Receber dano;
7. Entender a vida;
8. Conhecer a morte;
9. Acessar o hub;
10. Iniciar evolução de atributos e equipamentos.

### Hub Principal

Após o tutorial, o jogador poderá chegar a uma vila ou cidade ligada à Ordem do Vapor Arcano. Esse local funcionará como hub seguro.

No hub, o jogador poderá futuramente:

* Conversar com NPCs;
* Melhorar equipamentos;
* Comprar itens;
* Gerenciar progressão;
* Acessar novas áreas;
* Entender mais sobre a história;
* Preparar-se para missões.

---

## 10. Dificuldade e Balanceamento

Brass Souls é um jogo com inspiração soulslike, portanto sua proposta de dificuldade é ser constantemente desafiadora. A ideia não é criar uma experiência fácil ou excessivamente guiada, mas sim um jogo em que o jogador precise aprender com os erros, observar padrões, administrar recursos e tomar decisões com cuidado.

Mesmo no início do jogo, a dificuldade deve estar presente. O tutorial terá a função de ensinar as mecânicas principais, como movimentação, câmera, corrida, pulo, rolamento, backstep, vida, estamina, dano e morte. Porém, ensinar o jogador não significa tornar o jogo fácil. O tutorial deve explicar como jogar, mas ainda manter a sensação de perigo, pressão e consequência.

A dificuldade deve fazer parte da identidade do jogo. O jogador deve sentir que cada avanço foi conquistado por aprendizado, atenção e domínio das mecânicas. A proposta é que nunca exista uma área realmente fácil, mas sim desafios que evoluem em complexidade conforme o jogador avança.

### 10.1 Filosofia de Dificuldade

A dificuldade de Brass Souls deve ser baseada em:

* Leitura de padrões dos inimigos;
* Administração correta da estamina;
* Punição por ataques ou esquivas mal calculadas;
* Posicionamento durante o combate;
* Uso inteligente do espaço;
* Risco ao explorar áreas desconhecidas;
* Aprendizado por tentativa e erro.

O jogo não deve depender apenas de inimigos com muita vida ou muito dano. A dificuldade deve surgir da combinação entre mecânicas, inimigos, ambiente e decisões do jogador.

### 10.2 Tutorial

O tutorial será responsável por apresentar as mecânicas principais do jogo, mas sem remover completamente o desafio.

Durante o tutorial, o jogador aprenderá:

* Como se movimentar;
* Como controlar a câmera;
* Como correr;
* Como pular;
* Como rolar;
* Como executar backstep;
* Como funciona a estamina;
* Como funciona a vida;
* Como o personagem recebe dano;
* O que acontece ao morrer;
* Como interpretar o HUD.

Mesmo sendo uma área inicial, o tutorial deve transmitir a proposta do jogo: sobreviver exige atenção. O jogador deve entender desde cedo que gastar estamina sem pensar, atacar no momento errado ou ignorar inimigos pode resultar em morte.

### 10.3 Progressão da Dificuldade

A dificuldade do jogo deve crescer conforme o jogador avança, mas nunca deve existir uma área completamente fácil. O que muda ao longo da progressão é a complexidade dos desafios.

Na fase inicial, o jogador enfrenta inimigos mais simples, mas ainda perigosos. Em fases intermediárias, surgem inimigos em grupo, emboscadas e espaços mais apertados. Em fases avançadas, o jogador lida com inimigos mais agressivos, ataques variados, dano elemental e menor margem de erro.

### 10.4 Balanceamento

O balanceamento gira em torno de:

* Vida;
* Estamina;
* Dano recebido;
* Custo de ações;
* Tempo de regeneração;
* Velocidade dos inimigos;
* Espaço disponível no cenário;
* Quantidade de inimigos;
* Tipos de dano;
* Punição por erro.

A estamina deve ser um dos principais elementos de balanceamento. O jogador não deve conseguir correr, rolar e atacar sem pensar. Ações defensivas, como rolamento e backstep, devem ter custo significativo, pois são ferramentas importantes de sobrevivência.

A vitalidade aumenta a vida máxima, permitindo que o jogador resista mais a ataques. A resistência aumenta a estamina máxima, permitindo mais ações antes da exaustão. Esses atributos ajudam na progressão, mas não devem eliminar o desafio central do jogo.

---

## 11. Inimigos

Os goblins são os inimigos principais do início do jogo. Eles representam a ameaça direta ao protagonista e são responsáveis pelo ataque ao vilarejo inicial. Porém, eles não agem sozinhos.

Existe um inimigo principal por trás dos goblins: uma entidade ou chefe capaz de controlar o Éter Negro. Por possuir domínio sobre essa matéria, ele consegue manipular, corromper e roubar almas. Esse controle permite que ele use os goblins como força de ataque, espalhando destruição e capturando almas para seus próprios objetivos.

Esse chefe é uma ameaça central para a narrativa, pois está diretamente ligado ao sequestro da alma da irmã do protagonista e à corrupção causada pelo Éter Negro. Ele não é apenas um inimigo físico, mas também uma figura que representa o uso perverso da tecnologia, da magia e das almas.

### 11.1 Goblins

Os goblins são criaturas agressivas usadas como força de invasão. Eles atacam vilarejos, capturam almas e servem ao inimigo principal.

Comportamentos planejados:

* Patrulhar áreas;
* Detectar o jogador;
* Perseguir o jogador;
* Atacar quando estiverem próximos;
* Usar colisores de dano;
* Aplicar dano físico;
* Atuar em grupo;
* Pressionar o jogador durante o combate.

Mesmo sendo inimigos iniciais, os goblins não devem ser tratados como ameaças fáceis. Eles devem ensinar o jogador a respeitar o combate, administrar estamina e evitar ser cercado.

### 11.2 Inimigo Principal

O inimigo principal é o chefe que controla os goblins por meio do Éter Negro. Ele possui conhecimento ou poder suficiente para manipular essa substância e usá-la para roubar almas.

Características narrativas:

* Controla ou influencia os goblins;
* Possui domínio sobre o Éter Negro;
* Consegue roubar ou aprisionar almas;
* Está ligado ao ataque ao vilarejo;
* Está ligado ao sequestro da alma da irmã do protagonista;
* Representa a principal ameaça da história;
* Usa o Éter como fonte de poder.

Esse personagem deve funcionar como um dos principais objetivos do jogador. A jornada de vingança e resgate leva o protagonista até ele, tornando esse chefe um marco importante da narrativa.

### 11.3 Inimigos Mais Fortes

Inimigos mais avançados poderão usar ataques especiais e diferentes tipos de dano.

Possibilidades:

* Dano físico;
* Dano mágico;
* Dano de fogo;
* Dano elétrico;
* Dano de Éter;
* Dano de estamina;
* Ataques que quebram poise;
* Ataques que forçam o jogador a esquivar;
* Ataques em grupo;
* Pressão constante sobre o jogador.

### 11.4 Chefes

Os chefes devem funcionar como grandes testes de domínio das mecânicas. Eles exigem que o jogador saiba administrar estamina, observar padrões, escolher o momento certo para atacar e respeitar o perigo de cada golpe.

O chefe principal ligado aos goblins deve ser aquele que controla o Éter Negro e utiliza essa matéria para roubar almas. Ele pode ser apresentado inicialmente como a força por trás do massacre do vilarejo e, posteriormente, como uma ameaça maior para o mundo.

Esse chefe deve representar o conflito central de Brass Souls: o uso do Éter como fonte de poder, corrupção e controle das almas.

---

## 12. Arte e Estética

Brass Souls mistura fantasia sombria com steampunk. A estética deve transmitir decadência, tecnologia instável, corrupção espiritual e um mundo onde o avanço mecânico cobra um preço alto das almas.

A identidade visual do jogo deve reforçar a presença do Éter Negro, das máquinas a vapor, da magia corrompida e da destruição causada pelos goblins.

### 12.1 Direção Visual

A direção visual deve seguir uma estética dark fantasy steampunk, com elementos mecânicos, mágicos e sombrios.

Elementos visuais principais:

* Máquinas a vapor;
* Engrenagens;
* Tubulações;
* Metal envelhecido;
* Armaduras mecânicas;
* Energia azul ligada ao Éter;
* Fumaça escura;
* Magia corrompida;
* Vilarejos destruídos;
* Ambientes industriais;
* Criaturas goblins;
* Ruínas contaminadas;
* Cenários sombrios.

O visual deve passar a sensação de um mundo em decadência, onde tecnologia e magia evoluíram juntas, mas também abriram espaço para corrupção, exploração e destruição.

### 12.2 Éter Negro

O Éter Negro é um dos elementos mais importantes da identidade visual do jogo. Ele deve ser representado como uma força instável, perigosa e poderosa.

Mesmo sendo chamado de “negro”, sua representação visual pode misturar sombras, fumaça escura e brilho azul arcano. Esse contraste ajuda a mostrar que o Éter é ao mesmo tempo fonte de energia e ameaça espiritual.

O Éter pode aparecer em:

* Máquinas;
* Armas;
* Armaduras;
* Olhos ou marcas de inimigos;
* Altares;
* Locais corrompidos;
* Efeitos de magia;
* Almas capturadas;
* Ataques especiais;
* Elementos do cenário.

### 12.3 Personagens

Os personagens devem seguir uma estética steampunk de fantasia, misturando armaduras, peças metálicas, couro, tecido, engrenagens e energia arcana.

A direção atual pode seguir uma abordagem low poly/cartoon estilizada, facilitando a produção de modelos e mantendo uma identidade visual consistente.

O protagonista deve transmitir a ideia de alguém vindo de um ambiente mais simples, mas que passa a evoluir com equipamentos ligados à tecnologia da Ordem do Vapor Arcano.

Os goblins devem ter aparência agressiva, tribal, corrompida ou mecânica, dependendo do nível de influência do Éter sobre eles.

O inimigo principal deve possuir uma aparência mais ameaçadora e simbólica, demonstrando domínio sobre o Éter Negro e sobre as almas. Seu design pode misturar elementos de líder, feiticeiro, máquina e corrupção espiritual.

### 12.4 Ambientes

Ambientes planejados:

* Vilarejo inicial destruído;
* Hub da Ordem do Vapor Arcano;
* Áreas industriais;
* Ruínas contaminadas por Éter;
* Florestas ou regiões isoladas;
* Acampamentos goblins;
* Masmorras mecânicas;
* Locais de extração ou armazenamento de Éter;
* Áreas marcadas por almas aprisionadas.

Os ambientes devem ajudar a contar a história do mundo, mostrando a diferença entre locais simples, cidades tecnológicas, áreas devastadas e regiões corrompidas pelo Éter.

### 12.5 Referências Visuais

Esta seção será usada para inserir imagens de exemplo do design do jogo, incluindo personagens, inimigos, ambientes, armas, armaduras, interface e estilo visual geral.

As imagens servirão como referência para manter consistência estética durante o desenvolvimento.

#### Exemplos de design do jogo

Inserir aqui imagens de referência visual.

Exemplos que podem ser adicionados:

* Protagonista;
![protagonista_modelo]([protagonista_modelo].png)

* Goblin;
![goblin_lanceiro](goblin_lanceiro.png)

* Chefe principal;
![boss_final_goblin](boss_final_goblin.png)

* Ferreira;
![mulher_ruiva_ferreira](mulher_ruiva_ferreira.png)

* Mercador;
![mercador](mercador.png)

* Vila steampunk e Hub Principal;
![vila_hub](vila_hub.png)

* Armas;

Adaga de Éter:
![adaga_eter](adaga_eter.png)

Espada Éter:
![espada_eter](espada_eter.png)

* Armaduras;
Armaduras Básicas Protagonista:
![armaduras_basicas_protagonista](armaduras_basicas_protagonista.png)


---

## 13. UI/UX

### Interfaces existentes

O projeto já possui:

* Menu inicial;
* Menu de novo jogo;
* Menu de carregamento;
* Slots de save;
* HUD de vida;
* HUD de estamina;
* Tela de morte “Você Morreu”.

### Objetivos de UX

A interface deve ser clara, direta e funcional. O jogador precisa entender rapidamente:

* Quanto de vida possui;
* Quanto de estamina possui;
* Quando está sem estamina;
* Quando recebeu dano;
* Quando morreu;
* Quais saves estão disponíveis;
* Quando não há slots livres.

O HUD deve ser limpo e priorizar as informações essenciais, como vida e estamina.

---

## 14. Programação

A programação do projeto está dividida em sistemas separados para facilitar manutenção e expansão.

### Sistemas principais

* Gerenciamento do jogador;
* Locomoção;
* Câmera;
* Atributos;
* Vida e estamina;
* UI;
* Save/load;
* Dano;
* Colisores;
* Efeitos;
* Animações;
* Áudio;
* Rede.

### Principais classes e responsabilidades

* PlayerManager: gerencia estados gerais do jogador, ações em execução, morte e controle global do personagem.

* PlayerLocomotionManager: controla movimentação, corrida, pulo, queda, rolamento, backstep e deslocamento baseado na câmera.

* PlayerCamera: controla a câmera em terceira pessoa, rotação, suavização, colisão e sensibilidade do mouse.

* PlayerStatsManager: gerencia vida, estamina, vitalidade, resistência, cálculo de valores máximos e regeneração de estamina.

* WorldSaveGameManager: controla criação, salvamento e carregamento de saves, incluindo múltiplos slots e arquivos JSON.

* UI Managers: controlam menu inicial, telas de save, HUD, barras de vida/estamina e tela de morte.

* DamageCollider: detecta colisões de dano e aplica efeitos ao alvo atingido.

* Instant Effects: representam efeitos aplicados imediatamente, como dano de vida e dano de estamina.

* Network Managers: estruturam a base de coop com Unity Netcode, sincronizando informações importantes entre jogadores.

* Audio Managers: controlam reprodução de sons associados a ações do personagem, como rolamento.

---

## 15. Música e Efeitos Sonoros

Atualmente, o projeto ainda não possui músicas definidas.

A trilha sonora será uma implementação futura e deverá seguir o clima de fantasia sombria com steampunk. A ideia é utilizar sons que transmitam tensão, decadência, tecnologia instável e mistério.

### Direção sonora planejada

* Trilhas sombrias e atmosféricas;
* Sons metálicos;
* Ruídos de vapor;
* Engrenagens;
* Máquinas;
* Energia do Éter;
* Magia corrompida;
* Impactos de armas;
* Sons de dano;
* Sons de morte;
* Sons de interface.

### Estado atual

O projeto possui uma estrutura inicial de áudio, incluindo som de rolamento. Essa base pode ser expandida futuramente para passos, ataques, impactos, ambiente, inimigos, interface e trilha sonora.

---

## 16. ## QA — Testes e Validação

O projeto ainda não possui testes automatizados implementados. A validação atual é feita por testes manuais dentro da Unity, verificando se os sistemas principais funcionam corretamente durante a execução do jogo.

Os principais pontos de QA atuais são:

- Testar movimentação do personagem: andar, correr, pular, rolar e executar backstep.
- Verificar consumo e regeneração de estamina.
- Confirmar cálculo de vida por vitalidade e estamina por resistência.
- Testar recebimento de dano, redução de vida e ativação da morte.
- Verificar se o colisor de dano não aplica dano repetido no mesmo alvo durante uma ação.
- Testar HUD de vida e estamina.
- Validar câmera em terceira pessoa, rotação, suavização e colisão com cenário.
- Verificar se os inputs de gameplay ficam ativos apenas na cena principal.
- Testar criação, carregamento e exclusão de saves em JSON.
- Validar múltiplos slots de save.
- Testar sincronização inicial de dados em rede com Unity Netcode, incluindo posição, rotação, movimento, vida, estamina e animações.

---

## 17. Sistemas Planejados

Sistemas que podem ser implementados futuramente:

* Combate completo com armas;
* Ataques leves e pesados;
* Bloqueio;
* Parry;
* Lock-on;
* Inventário;
* Equipamentos;
* Sistema de atributos completo;
* Evolução de personagem;
* IA de inimigos;
* Chefes;
* Sistema de quests;
* Diálogos;
* Loja;
* Forja;
* Sistema de almas ou recurso equivalente;
* Trilha sonora;
* Melhorias de coop.