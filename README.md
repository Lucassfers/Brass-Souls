# Download do game no itch.io 
https://ricklarroque.itch.io/brass-souls
senha: 2026

# Brass Souls

**Brass Souls** é um jogo digital em desenvolvimento no estilo **soulslike**, com ambientação **steampunk** e elementos de fantasia sombria. O mundo é movido por máquinas a vapor e por uma energia mística chamada **Éter**, uma matéria azul que alimenta armas e máquinas e afeta diretamente a alma dos seres vivos.

O jogo faz parte de um projeto acadêmico, com foco em documentação, prototipagem, jogabilidade, level design, arte, programação e testes.

## Sobre o jogo

Em **Brass Souls**, o jogador controla um guerreiro num mundo dominado pela tecnologia steampunk e por criaturas corrompidas pelo Éter. A proposta é uma experiência difícil, inspirada nos soulslike: o jogador aprende com os erros, observa os inimigos e domina o combate para avançar.

A dificuldade é central no projeto. O tutorial ("Como Jogar") ensina os comandos e as mecânicas básicas, mas o jogo não é fácil: há inimigos perigosos e um chefe que exige atenção, estratégia e domínio das mecânicas.

## Principais características

* Jogo no estilo **soulslike**, em terceira pessoa
* Ambientação **steampunk** com a energia azul chamada **Éter**
* Combate corpo a corpo: ataque leve, ataque pesado, guarda, aparar, golpe crítico e esquiva
* Inimigos goblins controlados por uma entidade principal
* Chefe com domínio sobre o Éter e as almas
* Caldeiras da Ordem como pontos de descanso e renascimento
* Visual cartoon, low poly e estilizado
* Save de personagem em slots (novo jogo / carregar jogo)
* Base em rede com **Netcode for GameObjects** (o jogo roda como host local)

## Tecnologias utilizadas

* **Unity 6** (versão do editor: `6000.0.70f1`)
* **C#**
* **Universal Render Pipeline (URP)**
* **Input System**
* **Netcode for GameObjects**
* **Cinemachine** e **AI Navigation (NavMesh)**
* **Git** e **GitLab**

## Como baixar e jogar (executável)

Para só jogar, sem abrir a Unity, baixe a versão pronta no itch.io:

1. Acesse **<https://ricklarroque.itch.io/brass-souls>**.
2. Digite a senha **`2026`** para liberar a página.
3. Clique em **Download** e baixe o arquivo do Windows.
4. Se o download vier em `.zip`, extraia numa pasta (clique direito → **Extrair tudo**). Não rode o jogo de dentro do `.zip`.
5. Abra a pasta extraída e dê dois cliques no `.exe` do jogo.
6. Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações** → **Executar assim mesmo**.

Os controles estão na seção [Controles](#controles) e também no tutorial **Como Jogar**, dentro do jogo.

As seções abaixo são para quem quer abrir o projeto na Unity, editar ou gerar o próprio executável.

## Requisitos (para abrir o projeto na Unity)

* Windows 10 ou 11 (64 bits)
* [Git](https://git-scm.com/downloads)
* [Unity Hub](https://unity.com/download)
* Unity Editor **6000.0.70f1** (instalado pelo Unity Hub)
* Cerca de 15 GB livres em disco: o repositório tem mais de 4 GB e a Unity gera a pasta `Library/` na primeira abertura

## Como baixar o projeto

1. Abra um terminal (PowerShell, Git Bash ou Prompt de Comando).
2. Clone o repositório:

   ```bash
   git clone https://gitlab.com/senac-projetos-de-desenvolvimento/2026-1-henrique_laroque/brass-souls.git
   ```

3. Entre na pasta do projeto:

   ```bash
   cd brass-souls
   ```

O clone pode demorar, porque o repositório é grande. A branch padrão é a `main`, que tem a versão estável. A versão em desenvolvimento fica na `dev` (`git checkout dev`).

> Não use "Download ZIP" no GitLab para jogar: o ZIP não traz o histórico e, em projetos grandes, costuma vir incompleto. Prefira o `git clone`.

## Como abrir o projeto na Unity

1. Abra o **Unity Hub**.
2. Em **Installs**, instale a versão **6000.0.70f1** do editor, caso ainda não tenha. O Unity Hub também oferece instalar a versão certa quando você adiciona o projeto.
3. Em **Projects**, clique em **Add** → **Add project from disk** e selecione a pasta `brass-souls` que você clonou.
4. Abra o projeto. A primeira abertura demora vários minutos, porque a Unity importa todos os assets e cria a pasta `Library/`.
5. Se a Unity perguntar sobre abrir em **Safe Mode**, escolha **Ignore**. Se aparecer aviso de versão diferente, volte e instale a `6000.0.70f1`.

## Como jogar no editor

O jogo precisa começar pelo **menu principal**, porque é lá que ficam o gerenciador de rede e o sistema de save.

1. Na janela **Project**, abra `Assets/Scenes/Scene_Main_Menu_01.unity` (dois cliques).
2. Clique em **Play** (▶) no topo do editor.
3. Na tela de título, aperte qualquer botão.
4. Escolha **Novo Jogo** para criar um personagem, ou **Carregar Jogo** para continuar um save.
5. Toca a cinemática de abertura (qualquer tecla ou clique pula) e o jogo carrega a fase principal (`Scene_World_02`).

Para sair do modo de jogo, clique em **Play** de novo. Não abra a `Scene_World_02` direto e aperte Play: sem passar pelo menu, o jogador não é criado.

## Como gerar o executável (.exe)

1. Na Unity, vá em **File** → **Build Profiles**.
2. Escolha a plataforma **Windows** e confira, na lista de cenas, que estas duas estão marcadas, com o menu em primeiro:
   1. `Scenes/Scene_Main_Menu_01`
   2. `Scenes/Scene_World_02`

   A `Scene_World_01` (fase antiga) fica desmarcada.
3. Clique em **Build** e escolha uma pasta fora do projeto, ou a pasta `Builds/`, que é ignorada pelo Git.
4. Ao terminar, rode o `.exe` gerado na pasta escolhida. Para enviar o jogo a outra pessoa, mande a pasta inteira, não só o `.exe`.

## Controles

Teclado e mouse. Os mesmos comandos aparecem no tutorial **Como Jogar**, dentro do jogo.

| Ação | Comando |
|------|---------|
| Andar | `W` `A` `S` `D` |
| Câmera | Mouse |
| Correr | Segurar `Shift` |
| Ataque leve (combo) | Clique esquerdo |
| Ataque pesado | `Shift` + clique esquerdo (segure para carregar) |
| Travar alvo | Clique na roda do mouse (mova o mouse para trocar de alvo) |
| Guarda | Segurar clique direito |
| Aparar | Tocar o clique direito no momento do golpe |
| Golpe crítico | Clique esquerdo no inimigo atordoado |
| Rolamento | `Espaço` + direção |
| Passo atrás | `Espaço` parado |
| Ataque na esquiva | `Espaço` + clique esquerdo |
| Interagir (portões, caldeiras, névoa, anotações) | `E` |
| Trocar arma da mão direita / esquerda | `Shift` + roda do mouse para cima / para baixo |
| Pausar / configurações | `Esc` |
| Mostrar FPS | `F3` |

## Estrutura do projeto

```text
brass-souls/
├── Assets/
│   ├── Art/            # modelos, animações, áudio, ambiente
│   ├── Data/           # dados do jogo (ScriptableObjects)
│   ├── Prefabs/        # personagens, inimigos, armas, UI
│   ├── Resources/      # assets carregados em tempo de execução
│   ├── Scenes/         # Scene_Main_Menu_01, Scene_World_02 e outras
│   ├── Scripts/        # código C# (combate, personagens, IA, UI, save, história)
│   └── Tests/          # testes automatizados (Unity Test Framework)
├── docs/               # documentação do jogo e planos de desenvolvimento
├── Packages/           # pacotes da Unity usados pelo projeto
├── ProjectSettings/    # configurações do projeto
└── README.md
```

Pastas como `Library/`, `Temp/`, `Logs/` e `UserSettings/` são geradas pela Unity e não vão para o repositório.

## Documentação

A documentação completa do jogo está em [`docs/documentacao.md`](docs/documentacao.md). Ela cobre:

* Visão geral do jogo
* Público-alvo e plataformas
* Produção
* Jogabilidade
* Regras e estrutura do jogo
* Fluxo do jogador
* Sistema e protótipo
* Level design
* Dificuldade e balanceamento
* Comportamento dos inimigos
* Arte e estética
* UI/UX
* Programação
* Música e efeitos sonoros
* QA e testes

A pasta `docs/` também tem o artigo do projeto, o plano da fase principal, o plano de testes de FPS e artes de referência dos personagens.

## Problemas comuns

* **A Unity pede outra versão do editor:** instale a `6000.0.70f1` pelo Unity Hub. Abrir com outra versão pode converter arquivos e quebrar o projeto.
* **Apertei Play e o personagem não apareceu:** comece pela cena `Scene_Main_Menu_01`, não pela fase.
* **Cena aparece rosa ou sem materiais:** espere a importação terminar. Se continuar, feche a Unity, apague a pasta `Library/` e abra o projeto de novo (a Unity recria a pasta).
* **Erros de compilação no Console logo na primeira abertura:** espere a Unity baixar os pacotes do `Packages/manifest.json`. Alguns vêm do GitHub, então é preciso estar conectado à internet.

## Status do projeto

Em desenvolvimento. Versão atual: **0.20.2**.

Foco atual:

* Protótipo jogável da fase principal e da luta com o chefe
* Ajuste das mecânicas de combate
* Animações próprias dos personagens e inimigos
* Ambientação visual e áudio
* Documentação técnica e GDD

## Equipe

Projeto desenvolvido para atividade acadêmica do curso de Análise e Desenvolvimento de Sistemas (SENAC).

### Integrantes

* Lucas Fernandes da Silva
* Henrique Laroque
