# Brass Souls: desenvolvimento de um protótipo *soulslike* em Unity com combate, gerenciamento de estamina e base multiplayer

**Lucas Fernandes da Silva; Henrique Laroque**

**Projeto acadêmico — Análise e Desenvolvimento de Sistemas**
**Estado analisado:** repositório até o commit `825c3f7b`, de 23 de setembro de 2026.

## Resumo

O desenvolvimento de jogos de ação em terceira pessoa exige integrar movimentação, câmera, animações, recursos do personagem e detecção de golpes de maneira coerente. Em jogos inspirados no estilo *soulslike*, essa integração é especialmente importante porque o combate depende da leitura das ações, do tempo de resposta e do gerenciamento de recursos. Este artigo apresenta o desenvolvimento do **Brass Souls**, um protótipo acadêmico criado em Unity e C# que combina fantasia sombria e estética *steampunk*. O objetivo é construir uma base jogável para experimentar locomoção, combate corpo a corpo, vida, estamina, salvamento e cooperação em rede. A metodologia deste relato consiste na análise do documento de design, da estrutura do projeto, dos scripts C# e do histórico recente de commits. O protótipo contém controle do personagem em terceira pessoa, esquiva, ataque leve acionado pelo mouse, consumo e regeneração de estamina, cálculo de dano por arma e colisor, interface de vida e estamina, salvamento em JSON e uma estrutura inicial de sincronização com Unity Netcode for GameObjects. As alterações mais recentes concentraram-se na cadeia entre entrada do ataque, animação, abertura do colisor, aplicação do dano e comunicação em rede. O resultado é uma base técnica para o combate, ainda sem evidências documentadas de testes com usuários, inteligência artificial de inimigos ou campanha completa. São discutidas as limitações do estágio atual e as etapas necessárias para avaliar a experiência de jogo.

**Palavras-chave:** jogos digitais; *soulslike*; Unity; combate; estamina; multiplayer.

## 1. Introdução

Jogos de ação em terceira pessoa reúnem sistemas que precisam responder de forma consistente às decisões do jogador. Quando um ataque é executado, a entrada, a animação, a colisão, o dano e a resposta visual devem representar a mesma ação. Em uma proposta *soulslike*, a administração de vida e estamina reforça o custo de cada movimento e dá sentido ao aprendizado por tentativa, erro e observação. Estudos sobre experiências com *Dark Souls III* associam momentos de aprendizado e conquista à avaliação positiva de desafios e mortes durante o jogo [2]. Isso fundamenta o interesse por uma dificuldade compreensível, sem significar que qualquer dificuldade produza uma boa experiência.

O **Brass Souls** é um projeto acadêmico de RPG de ação em terceira pessoa, ambientado em um universo de fantasia sombria e máquinas a vapor. Seu documento de design propõe que o Éter Negro alimente equipamentos e corrompa almas, dando contexto ao conflito do protagonista com goblins e com a entidade que os controla. A pergunta que orienta este relato é: **como organizar, em um protótipo Unity, os sistemas básicos de personagem e combate necessários para sustentar essa proposta sem tratar elementos narrativos ainda planejados como funcionalidades concluídas?**

O objetivo geral é descrever e analisar a base técnica implementada até setembro de 2026. Os objetivos específicos são identificar os componentes existentes, explicar o fluxo do ataque leve e do dano, relacionar as mecânicas com a proposta de design e delimitar as funcionalidades ainda pendentes. A Seção 2 apresenta a fundamentação; a Seção 3, o método de análise; a Seção 4, o desenvolvimento; e as Seções 5 a 7, os resultados, a avaliação, a discussão e as conclusões.

## 2. Fundamentação teórica e trabalhos relacionados

### 2.1. Experiência *soulslike* e dificuldade

O termo *soulslike* é usado para descrever jogos que incorporam elementos associados à série *Souls*, como combate exigente, consequências para erros, exploração e aprendizado dos padrões de confronto. Essas características variam entre títulos e não constituem uma lista obrigatória de mecânicas [3]. No *Brass Souls*, a inspiração aparece principalmente na intenção de oferecer combate deliberado e na limitação das ações pela estamina. A perda de recursos após a morte, os chefes e os pontos de descanso pertencem ao planejamento do jogo; este artigo não os apresenta como recursos já implementados.

Petralito *et al.* [2] observaram, em pesquisa com jogadores de *Dark Souls III*, que dificuldade e morte podem anteceder experiências de aprendizado e conquista. Para o projeto, essa relação sugere um critério de design: o jogador deve poder entender o resultado de suas ações e ajustar sua estratégia. A adequação concreta da dificuldade do *Brass Souls* depende de testes com jogadores, ainda não documentados.

### 2.2. Mecânicas, comportamento e percepção

O modelo MDA (*Mechanics, Dynamics, Aesthetics*) distingue as regras implementadas, os comportamentos produzidos na interação e a experiência percebida pelo jogador [1]. No contexto deste protótipo, custos de estamina, duração das animações e janelas de colisão são mecânicas. A decisão de atacar, recuar ou esperar a regeneração é uma dinâmica esperada. Tensão e sensação de domínio são efeitos pretendidos, mas não podem ser afirmados como resultados sem observação de jogadores.

### 2.3. Inteligência artificial para inimigos

Controladores de estados finitos são uma forma de selecionar comportamentos de agentes, inclusive em jogos digitais [4]. Estados como patrulha, percepção, perseguição, ataque e recuperação oferecem uma estrutura possível para os goblins previstos no documento de design. **Essa estrutura é uma proposta de evolução:** a análise dos scripts próprios do projeto não identificou um controlador de inimigo ou uma máquina de estados de IA já integrada ao jogo. A presença de animações e recursos importados com nomes de inimigos não comprova uma IA funcional.

### 2.4. Desenvolvimento acadêmico de jogos

Araujo *et al.* [5] descrevem uma metodologia educacional com etapas de pesquisa, planejamento, prototipação, testes, retorno e correção. Esse percurso ajuda a interpretar o *Brass Souls* como um protótipo iterativo: o documento de design estabelece a visão do produto, enquanto os commits mostram incrementos técnicos. Neste relato, a existência dessas etapas na literatura serve como referência para organizar o trabalho; não se presume que todas já tenham sido executadas formalmente pela equipe.

## 3. Metodologia

Este é um **relato técnico descritivo**, baseado em análise documental do repositório. Foram examinados o `README.md`, o *Game Design Document* em `docs/documentacao.md`, a árvore de `Assets`, os scripts próprios em `Assets/Scripts`, as configurações de Unity e pacotes, os prefabs e cenas principais, além dos commits recentes da branch de desenvolvimento. A data de corte corresponde ao commit `825c3f7b`. Não foram coletados dados de usuários nem realizadas medições de desempenho para este artigo.

O processo de desenvolvimento observável combina definição conceitual no GDD, prototipação em Unity, implementação incremental em C# e versionamento por Git. O projeto utiliza **Unity 6, versão 6000.0.70f1**, **Input System** para comandos, **Universal Render Pipeline** para renderização e **Netcode for GameObjects** para a base de rede, conforme `ProjectSettings/ProjectVersion.txt` e `Packages/manifest.json`. Os dados de personagem são serializados em JSON na pasta persistente da aplicação. A documentação do Netcode distingue variáveis de rede para estado compartilhado e chamadas remotas para eventos, distinção relevante para analisar o fluxo de ações e dano do jogo [6].

Para evitar confundir intenção e entrega, cada elemento foi classificado neste texto como **implementado/estruturado**, **planejado** ou **não verificado em execução**. A presença de código e recursos no repositório demonstra uma implementação, mas não substitui a validação no editor, em uma build ou em uma sessão multiplayer.

## 4. Desenvolvimento do Brass Souls

### 4.1. Conceito, universo e direção visual

O projeto propõe um RPG de ação em terceira pessoa para PC. O protagonista sobrevive à destruição de seu vilarejo e procura a alma da irmã, capturada durante um ataque de goblins. No universo descrito pelo GDD, o **Éter Negro** é uma fonte de energia capaz de mover máquinas e alterar seres vivos. A Ordem do Vapor Arcano, a ferreira, o mercador e o chefe que controla os goblins compõem a direção narrativa e a progressão pretendida. São elementos de concepção, ainda sem a correspondente campanha completa comprovada no protótipo.

A direção visual combina fantasia sombria, tecnologia a vapor e arte estilizada. O repositório contém modelos, materiais, animações, efeitos e imagens conceituais em `docs/`. Esses arquivos ajudam a comunicar a identidade do projeto, mas a presença de uma imagem conceitual não significa que o personagem ou ambiente esteja finalizado dentro da cena jogável.

![Conceito visual do protagonista do Brass Souls](protagonista_modelo.png)

*Figura 1 — Referência conceitual do protagonista presente na documentação do projeto; não representa, por si só, uma captura do jogo em execução.*

### 4.2. Arquitetura do protótipo

Os scripts do projeto se distribuem entre gerenciadores de personagem, jogador, efeitos, colisores, itens, interface, salvamento e mundo. As classes `CharacterManager` e `CharacterNetworkManager` concentram estados comuns de personagem; classes `Player*` especializam entrada, locomoção, câmera, estatísticas, inventário, equipamentos e combate. Armas são representadas por objetos de dados (`WeaponItem`) e associadas a modelos e ações. Essa separação permite que o custo e o dano de uma arma sejam configurados sem concentrar toda a lógica em um único controlador.

O repositório possui uma cena de menu (`Scene_Main_Menu_01`), uma cena de mundo (`Scene_World_01`) e prefabs para jogador, câmera, interface e gerenciadores globais. A estrutura favorece a evolução do protótipo, embora a integração entre os componentes ainda precise ser verificada em testes de execução. O sistema de entrada ativa os comandos de jogabilidade na cena de mundo e os desativa nas demais cenas.

### 4.3. Movimentação, câmera e recursos

O jogador se move em relação à orientação da câmera e dispõe de caminhada, corrida, salto, rolamento e *backstep*. A câmera em terceira pessoa possui rotação por mouse, suavização e tratamento de colisão com o cenário. Vida e estamina são recursos de `NetworkVariable`; os valores máximos são calculados a partir de vitalidade e resistência. A corrida, o salto e a esquiva consomem estamina, enquanto a regeneração ocorre após um intervalo sem gasto. As barras de interface expõem os dois recursos ao jogador.

Essas regras criam a base para escolhas de risco. O custo de esquiva ou ataque limita a repetição indiscriminada das ações, e a regeneração cria momentos de espera e reposicionamento. A experiência efetiva de ritmo e dificuldade, porém, ainda requer avaliação em sessões de jogo.

### 4.4. Ataque leve e dano de arma

Os commits de setembro de 2026 mostram a passagem de uma estrutura de personagem e hitbox para uma primeira cadeia de ataque corpo a corpo. O commit `22410891` conectou a ação de arma ao botão principal do mouse; `d6e92a70` integrou uma animação de ataque leve; `dbe63803` vinculou o ataque ao gasto de estamina; e `25774714` acrescentou o dano da arma por colisor. O commit `825c3f7b` incorporou essa última alteração à branch de desenvolvimento. O commit `7a43a730`, no mesmo período, removeu um pacote de animações do versionamento, uma mudança de organização de recursos e não uma mecânica adicional.

No fluxo implementado, `PlayerInputManager` detecta o comando M1 e solicita ao `PlayerCombatManager` a ação associada à arma da mão direita. `LightAttackWeaponAction` verifica posse do personagem, estamina disponível e contato com o chão antes de iniciar a animação. O tipo de ataque e a arma em uso orientam o custo de estamina. Eventos ligados à animação abrem e fecham o colisor da arma por meio de `PlayerEquipmentManager`. Quando o colisor toca outro personagem, `MeleeWeaponDamageCollider` ignora o próprio atacante, aplica o modificador do ataque leve aos valores da arma e registra alvos já atingidos para evitar múltiplos danos no mesmo golpe. A lista é limpa quando o colisor é fechado.

O efeito `TakeDamageEffect` soma os valores de dano disponíveis, arredonda o resultado e reduz a vida do alvo que possui o objeto na rede. O código já declara categorias física, mágica, fogo, elétrica e Éter, além de campos de *poise*; defesa, absorção, bloqueio, invulnerabilidade, atordoamento e efeitos acumulativos aparecem como pontos de expansão. Portanto, o resultado atual deve ser descrito como **um ataque leve com cálculo básico de dano**, e não como um sistema de combate completo.

```text
Entrada M1 → ação da arma → verificação de condições → animação do ataque
          → abertura do colisor → identificação do alvo → efeito de dano
          → redução de vida → fechamento do colisor
```

*Figura 2 — Fluxo lógico do ataque leve identificado nos scripts do protótipo.*

### 4.5. Estrutura de rede

O projeto usa `NetworkVariable` para compartilhar posição, rotação, movimento, vida, estamina, atributos e identificação de equipamentos. As ações de animação e arma, assim como a notificação de dano, passam por chamadas remotas entre cliente e servidor. O cálculo final do dano é aplicado pelo objeto que detém a propriedade de rede do personagem atingido. Essa estrutura constitui uma **base para cooperação online**, não uma comprovação de uma experiência cooperativa completa. Em particular, sincronização visual, consistência do dano, segurança de validação no servidor e comportamento sob latência precisam ser examinados em testes com host e cliente. A documentação oficial da Unity apresenta RPCs para eventos e variáveis de rede para estados persistentes [6].

### 4.6. Interface, salvamento e organização do mundo

O protótipo inclui menu inicial, criação e carregamento de partida, interface de vida e estamina e tela de morte. Os dados de personagem são gravados em JSON, com campos para cena, posição, vida, estamina, vitalidade e resistência. O gerenciador de salvamento prevê dez slots. Essa persistência dá suporte ao ciclo de entrada no jogo e continuidade da partida; a análise do código não equivale a um teste de integridade de todos os slots.

O level design descrito no GDD prevê um tutorial durante o ataque ao vilarejo, seguido por um hub com serviços de ferreira e mercador e, depois, áreas de exploração. A intenção é apresentar controles e recursos antes de encontros progressivamente mais complexos. O repositório já contém uma cena de mundo e recursos visuais, mas não há evidência documental suficiente para afirmar que tutorial, hub, distribuição final de inimigos e chefes estejam concluídos.

### 4.7. Inimigos e chefe previstos

Goblins e um antagonista que domina o Éter Negro dão sentido narrativo aos futuros confrontos. A IA pode ser estruturada em estados de repouso, detecção, perseguição, ataque, recuperação e retorno. O projeto dispõe de uma dependência de navegação da Unity e de recursos de animação importados, mas os scripts próprios analisados não implementam ainda essa sequência de comportamento. O chefe, as variações de goblins e seu balanceamento pertencem aos trabalhos futuros.

## 5. Resultados e avaliação

O resultado observável é um **protótipo técnico em evolução**. Há código, cenas e prefabs para controlar um personagem em terceira pessoa, administrar vida e estamina, executar esquiva e ataque leve, calcular dano básico de arma, exibir informações na interface, salvar dados e iniciar uma estrutura de rede. A sequência de commits torna especialmente visível a evolução recente do combate, desde a entrada M1 até o dano aplicado por contato da arma. Não se identificaram, nos scripts próprios, IA de goblins, combate completo com defesa e contra-ataque, chefe funcional ou progressão avançada de personagem.

O GDD relata validação manual na Unity para movimentação, câmera, recursos, dano, morte, interface, salvamento e sincronização inicial. Entretanto, o repositório não apresenta protocolo de teste, logs de execução, resultados quantitativos, testes automatizados ou amostra de participantes que permitam afirmar taxas de sucesso ou qualidade percebida. Assim, esta seção registra **funcionalidades implementadas e procedimentos de verificação descritos**, sem transformar esses registros em evidência de desempenho ou aprovação por usuários.

Uma avaliação posterior pode medir: resposta entre clique e início da animação; custo real de estamina por ação; número de danos aplicados por golpe; clareza da janela de ataque; funcionamento de salvar e carregar nos dez slots; e consistência de vida, animação e colisão em uma sessão host–cliente. Após essa verificação funcional, testes com jogadores podem investigar compreensão dos controles, leitura dos golpes, percepção de justiça da dificuldade e causas de morte relatadas.

## 6. Discussão

A principal contribuição técnica do estágio atual é a integração inicial entre recursos do personagem e ataque corpo a corpo. A estamina dá custo ao ataque, enquanto a abertura temporária do colisor associa o dano ao período animado do golpe. A separação entre dados da arma, ação, equipamento, colisor e efeito de dano permite ampliar o conjunto de armas e ataques. O uso de componentes de rede desde cedo também prepara o código para uma modalidade cooperativa, embora aumente a necessidade de verificar posse, sincronização e consistência das ações.

Há limites importantes. O documento de design descreve uma experiência maior do que o protótipo atual. Uma dificuldade alta só poderá ser considerada adequada quando inimigos, sinais de ataque, respostas de dano e progressão estiverem implementados e observados com jogadores. Os campos para tipos de dano e *poise* indicam extensibilidade, mas ainda não constituem um sistema completo de resistências ou atordoamento. Por fim, esta análise foi feita a partir do repositório e da documentação; não houve execução do projeto no editor nem coleta independente de métricas. Esses limites impedem conclusões sobre estabilidade, qualidade do multiplayer ou experiência efetiva de combate.

## 7. Considerações finais e trabalhos futuros

O **Brass Souls** já reúne os elementos técnicos de um protótipo de ação em terceira pessoa: personagem controlável, câmera, vida, estamina, esquiva, interface, salvamento, ataque leve, dano básico de arma e estrutura inicial de rede. Os commits recentes avançaram precisamente no fluxo que une comando, animação, custo, colisão e efeito de dano. O projeto ainda está distante da experiência completa descrita no GDD, principalmente quanto a inimigos com IA, chefe, fases, progressão e avaliação com usuários.

Como próximos passos, recomenda-se validar o fluxo de combate em host e cliente; implementar e testar defesa, invulnerabilidade e reações a dano; criar inimigos com estados de comportamento verificáveis; integrar tutorial e hub; e conduzir sessões de jogo com registro de observações. Esses passos permitirão avaliar se as mecânicas implementadas produzem, de fato, o desafio compreensível e a progressão por aprendizado pretendidos pelo projeto.

## Referências

[1] HUNICKE, Robin; LEBLANC, Marc; ZUBEK, Robert. **MDA: A Formal Approach to Game Design and Game Research**. *AAAI Workshop*, 2004. Disponível em: <https://aaai.org/papers/ws04-04-001-mda-a-formal-approach-to-game-design-and-game-research/>. Acesso em: 29 set. 2026.

[2] PETRALITO, Serge; BRÜHLMANN, Florian; ITEN, Glena; MEKLER, Elisa D.; OPWIS, Klaus. **A good reason to die: How avatar death and high challenges enable positive experiences?** 2017. DOI: 10.1145/3025453.3026047. Disponível em: <https://edoc.unibas.ch/entities/publication/82b2cf14-c0c9-40da-a926-7c1897c7f98d>. Acesso em: 29 set. 2026.

[3] GUZSVINECZ, Tibor. **The Soulsification of video games**. *Multimedia Tools and Applications*, v. 84, p. 14827–14853, 2025. DOI: 10.1007/s11042-024-19628-4. Disponível em: <https://link.springer.com/article/10.1007/s11042-024-19628-4>. Acesso em: 29 set. 2026.

[4] BONET, Blai; PALACIOS, Hector; GEFFNER, Hector. **Automatic Derivation of Finite-State Machines for Behavior Control**. *Proceedings of the AAAI Conference on Artificial Intelligence*, v. 24, n. 1, p. 1656–1659, 2010. DOI: 10.1609/aaai.v24i1.7706. Disponível em: <https://ojs.aaai.org/index.php/AAAI/article/view/7706>. Acesso em: 29 set. 2026.

[5] ARAUJO, Luiz F. A.; SILVA, Cristiane S. da; SILVA, Anderson P.; MACHADO, Tiago L. A. **Metodologia de Desenvolvimento de Jogos Digitais para o Ensino Técnico de Nível Médio**. *Anais do SBGames*, 2016. Disponível em: <https://www.sbgames.org/sbgames2016/downloads/anais/157290.pdf>. Acesso em: 29 set. 2026.

[6] UNITY TECHNOLOGIES. **Get started with Netcode for GameObjects**. *Unity Learn*. Disponível em: <https://learn.unity.com/tutorial/get-started-with-netcode-for-gameobjects>. Acesso em: 29 set. 2026.

### Fontes internas do projeto

- `README.md` e `docs/documentacao.md` — visão do jogo e estado declarado do protótipo.
- `Assets/Scripts/` — implementação dos sistemas descritos.
- `ProjectSettings/ProjectVersion.txt` e `Packages/manifest.json` — versão do editor e dependências.
- Histórico Git da branch `dev` até `825c3f7b` — sequência das alterações recentes.
