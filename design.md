# Design de interface — Brass Souls

Guia visual do jogo. A primeira parte cobre as telas fora do combate (título, menu principal, carregar jogo, diálogos, morte e boss derrotado); a seção "Direção de arte — mundo e personagens" cobre os gráficos do mundo.
A HUD de combate tem detalhes próprios em `Assets/Art/UI/BrassSouls/HUD/README.md`.

## Identidade

Steampunk soulslike: metal envelhecido sobre preto, tipografia gravada e pouca cor.
Cada tela deve parecer parte do mesmo objeto, como placas de bronze da mesma máquina.

Princípios:

1. **Uma paleta, uma fonte.** Toda cor vem de um token da paleta ativa e todo texto usa Cinzel.
2. **Metal emoldura, texto informa, acento aponta.** O acento só marca foco e seleção.
3. **Silêncio.** Fundos pretos, ornamentos finos e animações lentas. Nada pisca e nada salta.
4. **Repetível.** As telas são montadas por builders no Editor; o visual nunca depende de ajuste manual na cena.

## Paleta

A paleta ativa é o asset atribuído em `BrassHudTheme.asset` > **Screens > Palette**.
Os presets ficam em `Assets/Art/UI/BrassSouls/Palettes/`. Padrão atual: **Bronze e Éter**.

### Tokens (Bronze e Éter)

| Token | Hex | Uso |
| --- | --- | --- |
| `ink` | `#000000` | Fundo de todas as telas, véu da morte (80%) e miolo do marcador do slot |
| `surface` | `#0D0D0D` | Diálogos, painel de detalhes (80%) e slot em repouso (55%) |
| `raised` | `#161616` | Slot selecionado (92%) |
| `scrim` | `#000000` a 94% | Véu atrás de diálogos |
| `metal` | `#A9844E` | Molduras, ornamentos, filetes, rótulos de destaque ("SLOT 01", "EXCLUIR") |
| `wornMetal` | `#554631` | Filete inferior do título e trilho de rolagem |
| `text` | `#D6CFB8` | Títulos, valores e textos principais |
| `textIdle` | `#A09C8B` | Botões e nomes em repouso |
| `textMuted` | `#868577` | Rótulos, dicas e detalhes secundários |
| `textDisabled` | `#5C5B52` | Botões desabilitados |
| `highlight` | `#E2C489` | Texto em hover ou selecionado |
| `accent` | `#4D94FF` | **Somente foco:** filete sob o botão selecionado, núcleo do marcador e feixe do slot (75%). É o mesmo azul da fumaça de éter da espada. |
| `death` | `#B9573F` | Letreiro "VOCÊ MORREU" |
| `victory` | `#E2C489` | Letreiro "GRANDE INIMIGO DERROTADO" |
| `mist` | `#6A7A8C` | Névoa da tela de saves (7%) e da morte (28%), em cinza-azulado de éter |
| `furnace` | `#0D0D0D` | Centro do halo atrás do logo |

Pressionado = `highlight` misturado 35% com branco. A paleta não cobre as cores dos recursos da HUD
(vida, stamina, mana, dano recente). Elas têm significado próprio e ficam em `BrassHudTheme`.

### Presets disponíveis

Todos compartilham os escuros neutros acima; mudam metal, textos, acento, morte, vitória, névoa e halo.

| Preset | Metal | Texto | Destaque | Acento | Morte | Vitória | Névoa | Halo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Bronze e Éter** (ativo) | `#A9844E` | `#D6CFB8` | `#E2C489` | `#4D94FF` | `#B9573F` | `#E2C489` | `#6A7A8C` | `#0D0D0D` |
| Latão e Brasa | `#B08D57` | `#D8CDB4` | `#E8BA6E` | `#E0782E` | `#C9573C` | `#E8BA6E` | `#7D7064` | `#160D0D` |
| Latão e Éter | `#B08D57` | `#D8CDB4` | `#E8C88A` | `#4AA3FF` | `#8FB8E8` | `#E8C88A` | `#6A7A8C` | `#0D0D16` |
| Ferro e Sangue | `#8E867A` | `#D1CABD` | `#E6DED0` | `#A8262E` | `#A3202A` | `#E6DED0` | `#6B6461` | `#160D0D` |

Os valores completos, incluindo `wornMetal`, `textIdle`, `textMuted` e `textDisabled`, estão em cada asset.

### Regra dos escuros

O projeto usa espaço de cor linear, e a UI é desenhada num alvo de 8 bits linear. Abaixo de ~`#30`,
cada canal só consegue exibir os degraus `00, 0D, 16, 1C, 22, 26, 2A, 2E, 31`, e qualquer outro valor é
arredondado **por canal**. Um preto levemente esverdeado como `#060807` aparece como `#000D0D`
(verde-azulado forte), e `#080706` aparece como `#0D0D00` (amarelado).

- Escuros (`ink`, `surface`, `raised`, `furnace`) usam exatamente esses degraus, com os três canais iguais.
- Um escuro colorido só é aceitável com um degrau de diferença, como no halo dos presets quentes e frios.
- A personalidade da paleta fica nos tons médios e claros, que não sofrem esse arredondamento.
- Em espaço linear, transparência escurece menos do que parece: 86% de preto ainda deixa ver o fundo.
  Por isso o véu dos diálogos usa 94%.

### Trocar ou criar uma paleta

1. Abra `Assets/Scenes/Scene_Main_Menu_01.unity`.
2. Em `Assets/Art/UI/BrassSouls/HUD/BrassHudTheme.asset`, escolha o preset em **Screens > Palette**.
   Para criar uma paleta, duplique um preset ou use **Create > Brass Souls > UI > Palette**.
3. Rode **Tools > Brass Souls > UI > Apply palette to all screens**. O comando salva a cena e os prefabs.
4. Entre em Play Mode e confira título, menu, carregar jogo, diálogos, morte e boss derrotado.

Botões, slots e "EXCLUIR" leem a paleta em tempo de execução. Fundos, molduras e textos fixos são
gravados pelo comando, então ele precisa ser executado depois de cada troca.

## Logo

A logo é gerada pelo script `Assets/Art/UI/BrassSouls/Logo/brass_souls_logo.py` (Python 3 com Pillow
e numpy). É desenho, não ilustração: geometria simétrica, a mesma fonte da interface e uma única luz.
Ela sai em camadas para o título poder animá-la:

| Arquivo | Conteúdo | Na tela |
| --- | --- | --- |
| `logo-back.png` | mostrador (algarismos e trilha de minutos) | estático; é a Image do banner |
| `logo-gear.png` | engrenagem inteira, quadrada e centrada no eixo | gira devagar |
| `logo-hand-hour/minute/second.png` | ponteiros apontando para o XII | seguem a hora local |
| `logo-front.png` | espada, éter, losangos dos arcos e letreiro | estático, por cima do mecanismo |
| `Ether Smoke.mat` | material da alma de éter (shader `BrassSouls/UI/Ether Smoke`) | cor e brilho da fumaça simulada |
| `logo-layout.json` | geometria lida pelo `BrassLogoBuilder` | — |
| `brass-souls-logo.png` | composição estática às 11:05:20 | uso fora do jogo |

- **Letreiro:** "BRASS SOULS" em Cinzel 82, com espaçamento 12. As palavras são alinhadas pela
  tinta visível, com vão de 62 para a lâmina passar exatamente no meio.
- **Coroa:** engrenagem de raio 186, com banda de 6,5, 48 dentes finos e um aro interno de 1,6.
  Ela some atrás da faixa do letreiro (±46,67 do eixo), como se o letreiro fosse uma placa sobre ela.
  Losangos fixos marcam onde os arcos entram na placa.
- **Espada:** pomo em losango, empunhadura com três anéis, guarda com losango central e lâmina que
  atravessa o vão das palavras até passar da coroa.
- **Mostrador:** dentro da coroa há algarismos romanos de 22 em raio 145 e uma trilha de minutos.
  A espada ocupa o eixo XII–VI e o letreiro o eixo III–IX, por isso esses quatro algarismos não aparecem.
  O quatro é **IIII**, a forma tradicional dos mostradores. Na metade de cima os algarismos são radiais,
  com o topo para fora; na de baixo, giram 180° para continuar legíveis. O mostrador usa o mesmo bronze
  10% mais escuro, para ficar atrás do aro e da espada.
- **Ponteiros:** hora e minuto em estilo losango; segundos em agulha com contrapeso em losango vazado.
  Eles pivotam atrás da lâmina e passam por trás das letras, sem recorte pela faixa: recortados, ficariam
  horas inteiras invisíveis perto do III e do IX. Na imagem estática marcam 11:05:20, em "V" acima do letreiro.
- **Éter:** a única cor além do metal, e só na espada. São duas gemas facetadas (pomo e guarda) e um filete
  fino na aresta central da lâmina, da guarda até quase a ponta (y 126 → 488; a ponta está em 500). Ele esmaece
  só no último trecho, a partir de y 445. Base `#3D8FE8`, filete `#5FA9EE`, brilho `#4AA3FF`.
- **Metal:** luz vinda de cima, à esquerda. O letreiro é marfim-dourado (`#F4EAD0` → `#A68551`).
  O emblema é bronze com faixas de reflexo (`#CFA25A` → `#553A1B`). As facetas da espada têm um lado
  claro e outro escuro, e o único quase-branco é o reflexo das arestas voltadas para a luz (`#FFF0C4`).
- **Proibido na logo:** faíscas, textura de sujeira, fumaça que não seja a alma de éter e ornamentos que
  não repitam formas já usadas (losango, filete, engrenagem, relógio). Brilho só no éter, fraco (35%) e
  curto (raio 3).
- **Peças que giram:** usam metal "torneado", simétrico, e sombra centrada, porque uma luz direcional
  gravada no sprite giraria junto. A luz de cima vem da Unity: a cópia de baixo da engrenagem fica a 80%,
  e o ponteiro escurece até 80% quando aponta para o VI.
- **Na tela:** retângulo de 1000 × 578 em y = +160, com tinta branca. A logo é marca e não muda
  com a paleta.

### Animação

Tudo é cosmético, local e usa tempo não escalado: não depende de pausa nem envia nada pela rede.

| Efeito | Componente | Comportamento |
| --- | --- | --- |
| Relógio | `BrassLogoClock` | Hora e minuto seguem `DateTime.Now`, contínuos. O de segundos dá um tique por segundo: salta de N−1 para N em 0,16 s, com leve passada (ease-out-back), e para. |
| Engrenagem | `BrassLogoClock` | 3°/s no sentido anti-horário (contra os ponteiros): uma volta a cada 2 min. As duas cópias giram juntas sob as máscaras. |
| Alma de éter | `BrassSoulSmoke` | Simulação de fluido em tempo real, na GPU, cuja única fonte é o filete azul da lâmina. Nunca se repete; veja abaixo. |

**Como a fumaça é feita:** a área `BS Soul Smoke` (144 × 548 unidades, de logo abaixo da ponta da lâmina até
acima da logo) tem uma textura de densidade de 256 × 974 (`RHalf`). O emissor segue o filete inteiro, lido de
`logo-layout.json`. A 30 passos por segundo, o shader
`Hidden/BrassSouls/Ether Smoke Sim` faz, num único `Blit`:

1. **Transporte:** leva a densidade por um campo de velocidade analítico, com advecção semi-lagrangiana e
   amostragem Catmull-Rom limitada (nítida, sem estourar). O campo soma:
   - turbulência sem divergência (curl noise com duas camadas que sobem em ritmos diferentes, para os
     redemoinhos evoluírem);
   - empuxo mais forte rente à lâmina (camada-limite de uma lâmina quente);
   - um descolamento lateral curto.
2. **Dissipação.**
3. **Emissão:** acrescenta o que o filete solta. O filete "respira", com sopros em pontos e momentos
   irregulares, cada um pendendo para uma face da lâmina, e apaga junto com o filete perto da ponta.

O shader de UI `BrassSouls/UI/Ether Smoke` (material `Logo/Ether Smoke.mat`) transforma a densidade em luz:
bordas finas em azul `#4D94FF`, núcleo denso em `#D1F0FF`, brilho vindo de um mip mais borrado e mistura
"screen", que clareia o bronze e as letras sem estourar para branco.

| Ajuste | Onde | Padrão |
| --- | --- | --- |
| Quantidade e ritmo dos sopros | `emission`, `breathing` | 1,7 · 0,7 |
| Subida e descolamento | `buoyancy`, `peel`, `peelReach` | 24 · 7 · 16 |
| Turbulência | `turbulence` (velocidade dos redemoinhos), `eddySize`, `laminar` (calma rente ao filete) | 32 · 14 · 0,15 |
| Duração | `dissipation` | 0,8 |
| Cor, opacidade e brilho | material `Ether Smoke` (`_Thin`, `_Dense`, `_Gain`, `_GlowStrength`, `_GlowMip`) | 1,3 · 0,3 · 3 |

Os valores do componente vivem no código: **Apply title logo** recria o `BrassSoulSmoke` com os padrões.
Para experimentar, mexa no Inspector em Play Mode; depois grave o que gostou nos padrões do script.

Montagem: `BrassLogoBuilder` (chamado por **Apply title and menu skin**, ou sozinho em **Apply title logo**)
lê `logo-layout.json` e monta o rig. A ordem é: mostrador (banner), engrenagem em duas `RectMask2D`
(acima e abaixo da faixa), ponteiros, placa da frente e fumaça. O rig tem `Canvas` próprio, para que só ele
seja refeito a cada quadro. No Editor, fora do Play Mode, a pose é a da imagem estática.

Para alterar, edite o script (nunca os PNGs) e rode `python Assets/Art/UI/BrassSouls/Logo/brass_souls_logo.py`.
Depois rode **Apply title logo** para o rig ler a geometria nova. A logo antiga, gerada por IA, continua em
`Assets/Art/UI Sprites/BrrassSouls Logo2.png`, sem uso.

## Tipografia

Fonte única: **Cinzel Regular** (`Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD SDF.asset`, licença OFL).
Cinzel não tem minúsculas: elas aparecem como versaletes. Escreva rótulos em caixa normal ("Novo Jogo").
Use caixa alta só em títulos e rótulos com espaçamento largo ("CARREGAR JOGO", "VOLTAR", "EXCLUIR").

| Papel | Tamanho / espaçamento | Exemplo |
| --- | --- | --- |
| Epitáfio | 80 (auto 38–80) / 7, eco animado | VOCÊ MORREU, GRANDE INIMIGO DERROTADO |
| Título de tela | 46 / 14 | CARREGAR JOGO |
| Nome em destaque | 34 / 3 | Nome no painel de detalhes |
| Título de diálogo | 30 / 2 | Excluir este personagem? |
| Nome na lista | 28 / 1 | Nome no slot |
| Item do menu principal | 26 / 5 | Novo Jogo, Carregar Jogo |
| Botão de diálogo | 24 / 4 | Sim, Não, OKAY |
| Ação de rodapé / valor | 22 / 5 · 22 / 1 | VOLTAR · 150 |
| Prompt | 21 / 5 | Aperte qualquer botão |
| Corpo e dicas | 19 / 2 | Selecione um personagem para carregar. |
| Rótulo | 17 / 3 | Tempo de jogo |
| Legenda em metal | 16 / 8 · 15 / 4 | SLOT 01 · EXCLUIR |
| Tecla | 13 / 1 | Enter, Del |

Regras: estilo Normal, sem negrito (a HUD de combate é a exceção), sem gradiente, sem quebra de linha
(`NoWrap` + reticências) e sem auto-size fora do epitáfio. Nunca use LiberationSans ou outra fonte padrão.

## Layout

- Resolução de referência **1920 × 1080**. Título e saves usam `MatchWidthOrHeight = 1` (altura); a HUD usa 0,5.
- A tela de saves é montada numa largura de 1640 e reduzida inteira em telas mais estreitas (4:3).
- Margem da HUD: 48 unidades. Botões do menu principal: 410 × 60, com passo de 72.
- Todo elemento é centralizado ou ancorado a uma borda. Não há posições soltas.

## Componentes

### Botão de menu — `BrassButtonVisual`

| Estado | Texto | Filete de foco (`accent`) | Letreiro |
| --- | --- | --- | --- |
| Repouso | `textIdle` | oculto | posição original |
| Hover (mouse) ou seleção (teclado/controle) | `highlight` | visível | +4 px à direita |
| Pressionado | `highlight` + 35% branco | 55% | +6 px |
| Desabilitado | `textDisabled` | oculto | — |

Transição de 0,16 s. Com mouse, o realce segue o hover; com teclado ou controle, segue a seleção.

### Slot de save — `UI_Character_Save_Slot`

- Repouso: fundo `surface` 55%, moldura `metal` 14%, nome `textIdle`, detalhes `textMuted`.
- Selecionado: fundo `raised` 92%, moldura `metal` 100%, nome `highlight`, detalhes `text`.
  Aparecem o marcador (losango `metal` com miolo `accent`), o feixe `accent` e a área "EXCLUIR".
- Transição de 0,15 s. "EXCLUIR" vai de `metal` para `highlight` no hover.

### Diálogo

O mesmo desenho vale para "Excluir este personagem?" e "Nenhum slot de personagem disponível".

- Véu `scrim` em tela cheia, superfície `surface` de 820 × 340 e moldura `Panel` em `metal` (812 × 332).
- Ornamento em `metal` a +124 (360 × 20). Título com 30 / 2.
- Botões de 240 × 58 a −102, em ±150, ou centralizado quando só existe um.
- O foco inicial fica sempre na opção segura ("Não", "OKAY"). Na tela de saves, Esc fecha o diálogo antes da tela.

### Painel de detalhes e dicas

- Painel: `surface` 80% com moldura `metal` 60%, linhas de 64 em 64 e filete `metal` 16% sob cada linha.
- Dica de tecla: chip `Panel` em `metal` 85% + tecla 13 / 1 + ação 19 / 2 em `text`.

### Ornamentos — `BrassGraphic`

Desenho vetorial em cor de vértice, sem textura: `Rule` (filete com losango), `Ornament` (divisor com
losango vazado), `Panel` (moldura chanfrada, iluminada no topo), `Diamond`, `Fade`, `Glow` e `Atmosphere`
(halo radial: centro = cor do gráfico, borda = `edge`).

## Telas

| Tela | Fundo | Destaques |
| --- | --- | --- |
| Título | `ink` + halo `furnace` | Logo com cores próprias, filete `metal`, prompt pulsando |
| Menu principal | igual ao título | Itens 26 / 5 com filete de foco `accent` |
| Carregar jogo | `ink` + névoa `mist` 7% + vinheta | Lista, painel de detalhes, rodapé com dicas, diálogo de exclusão |
| Morte | véu `ink` 80% + névoa `mist` 28% + vinheta | Epitáfio `death`, brasão `text`, filete `metal` |
| Boss derrotado | igual à morte | Epitáfio `victory`; mesma faixa, eco e tempos da morte |

## Movimento

Toda animação de interface usa tempo não escalado e funciona com o jogo pausado.

| Elemento | Tempo |
| --- | --- |
| Logo do título | entra em 1,2 s; o título ignora botões nos primeiros 0,3 s |
| Relógio, engrenagem e alma da logo | hora local, 3°/s e fluido simulado a 30 passos/s (veja "Logo > Animação") |
| Prompt "Aperte qualquer botão" | pulsa entre 70% e 92% de opacidade |
| Menu principal | entra em 0,25 s |
| Tela de saves e diálogos | fade de 0,2 s; o painel de detalhes cai para 35% ao trocar de personagem |
| Botões / slots | 0,16 s / 0,15 s |
| Morte | entra em 1,6 s, segura 3,4 s e sai em 1,5 s; letreiro parado (espaçamento 7) e eco atrás abrindo: espaçamento 7 → 26 e escala 1 → 1,12 |
| Boss derrotado | mesmos tempos da morte; eco abre bem pouco, como no Elden Ring: espaçamento 7 → 10 e escala 1 → 1,04. O eco parte do tamanho real do letreiro (auto-size) |

## Como alterar a interface

| O quê | Onde | Comando |
| --- | --- | --- |
| Paleta | `BrassUIPalette` + presets | Apply palette to all screens |
| Logo (camadas) | `Logo/brass_souls_logo.py` | Python; depois Apply title logo |
| Logo (montagem e animação) | `Editor/BrassLogoBuilder.cs`, `BrassLogoClock`, `BrassSoulSmoke` | Apply title logo |
| Título, menu e diálogo sem slots | `Editor/BrassUIStyler.cs` | Apply title and menu skin |
| Carregar jogo, slot e diálogo de exclusão | `Editor/BrassLoadMenuBuilder.cs` | Apply load menu |
| Morte e boss derrotado | `Editor/BrassHudSkinBuilder.cs` (`StyleDeath`, `StyleBossDefeated`) | Apply death screen |
| HUD de combate | `Editor/BrassHudSkinBuilder.cs` | Apply refined HUD |

Todos os comandos ficam em **Tools > Brass Souls > UI** e podem ser repetidos sem duplicar objetos.

Não faça:

- Escrever cor literal (`new Color(...)`) em builder ou script de UI das telas. Use um token.
- Usar o acento para decorar. Ele só aparece onde está o foco.
- Ajustar à mão objetos `BS ...` na cena: o próximo builder sobrescreve a mudança.
- Criar fundos escuros fora dos degraus da regra dos escuros.

## Direção de arte — mundo e personagens

Esta seção define como o jogo em si deve parecer: ambientes, personagens, iluminação e pós-processamento.
A interface acima continua escura e sóbria; o mundo é colorido e luminoso. O contraste é intencional.

### Conceito

**Fantasia mágica e steampunk, pintada e low poly, vista por uma lente PSX moderada.**

- **Base estética:** mundo estilizado, vivo e ensolarado, na linha de *Zelda: Breath of the Wild* e *Genshin Impact*:
  céu azul saturado, nuvens volumosas e brancas, vegetação em massas pintadas, ruínas antigas tomadas pelo musgo.
- **Geometria:** low poly. Silhuetas simples e legíveis, poucos detalhes modelados, detalhe vindo da textura e da cor.
- **Acabamento:** filtro retrô de época, puxado para PSX e para o visual pixelado do *Valheim*, **sem exagero**.
  A cena precisa continuar bonita e legível; o filtro dá textura e nostalgia, não é o protagonista.
- **Tema:** magia (éter azul, runas, cristais, ruínas místicas) convivendo com steampunk (latão, bronze,
  engrenagens, canos, caldeiras, rebites, vapor). O steampunk aparece como camada construída sobre um mundo
  natural e antigo, não como cidade industrial cinzenta.

### Pilares

1. **Natureza viva primeiro.** Grama, árvores e céu ocupam a maior parte do quadro e carregam a cor.
2. **Metal e éter como assinatura.** Latão/bronze nas construções e equipamentos; azul de éter (`#4D94FF`)
   como única "luz mágica" recorrente, igual à da espada e da logo.
3. **Retrô moderado.** Baixa resolução, texturas sem filtragem e pontilhado sutil; nada de distorção que
   atrapalhe o combate.
4. **Legibilidade de soulslike.** Inimigos, ataques e telegrafias sempre se destacam do cenário.

### Modelagem

- Personagens e inimigos: **low poly** (ordem de 1,5k–5k triângulos por personagem; bosses podem passar disso),
  proporções levemente estilizadas, formas grandes e bem definidas.
- Props e arquitetura: chanfros grossos em vez de detalhes finos; pedras e ruínas com cantos quebrados e facetados.
- Vegetação: copas em blocos/cartões grandes, não folha a folha. Grama em tufos densos, curta e com flores pontuais.
- Steampunk: engrenagens, canos e placas com poucos lados (8–12 segmentos em cilindros), leitura pela silhueta.
- Evite: subdivisão alta, sculpt detalhado, normal maps carregando o detalhe principal.

### Texturas

- **Resolução baixa e intencional:** em geral 128–512 px; texel density consistente entre assets próximos.
- **Filtragem `Point` (sem filtro)** nas texturas do mundo para o aspecto pixelado; mipmaps ligados para evitar cintilação.
- Pintadas à mão ou com cor chapada + gradientes simples. Pouco ruído fotográfico.
- Detalhe pintado (musgo, desgaste, rebites, ornamentos gravados) em vez de modelado.
- Metal: latão/bronze com faixas de reflexo pintadas, ferrugem e pátina verde discretas. Éter sempre emissivo.

### Cor

- Paleta saturada e quente de dia, como na referência de BotW/Genshin: verdes vivos, céu azul profundo,
  caminhos de terra dourada, pedra clara e acinzentada, flores roxas, brancas e amarelas como pontuação.
- Sombras **coloridas** (azuladas/esverdeadas), nunca pretas puras.
- Metais em ocre, latão e cobre; éter em azul `#4D94FF` a ciano claro `#D1F0FF`.
- À noite e em áreas internas, a paleta esfria (azul e violeta) e o fogo/éter viram as principais fontes de cor,
  como na referência da fogueira.
- Inimigos e áreas hostis podem usar tons de ameaça (vermelho ferrugem, verde doentio), sem quebrar a harmonia geral.

### Iluminação e atmosfera

- Uma luz direcional forte (sol) com sombras bem definidas; luz ambiente generosa e colorida pelo céu.
- **Sombreamento estilizado:** toon/cel suave (2–3 faixas com transição curta) ou lambert simples com rampa de cor.
  Evite PBR realista "plástico".
- Neblina de distância azulada para profundidade e para esconder o LOD, como no horizonte da referência.
- Luzes locais (fogueiras, lanternas, cristais de éter, fornalhas) com brilho quente ou azul e bloom moderado.
- Partículas leves no ar: pólen e folhas de dia; faíscas e brasas perto de fogo e máquinas; névoa de éter em áreas mágicas.

### Pós-processamento — filtro retrô

Aplicado como passe de tela, ajustável e desligável nas opções de vídeo.

| Efeito | Alvo | Observação |
| --- | --- | --- |
| Pixelização | render interno ~1/3 da tela (ex.: 640 × 360 em 1080p), upscale `Point` | Moderado: personagens devem continuar legíveis a média distância. A UI **não** é pixelada. |
| Redução de cor | ~5–6 bits por canal | Posteriza levemente os gradientes do céu e da luz. |
| Dithering | ordenado (Bayer 4×4), baixa intensidade | Visível nas transições de sombra, neblina e céu, como na referência do Valheim. |
| Vertex snapping (wobble PSX) | **leve ou desligado** | Só uma sugestão; nunca deve tremer a câmera em combate. |
| Affine texture warping | desligado | Distorce demais a leitura do cenário. |
| Bloom | moderado | Fogo, éter e sol nas bordas das nuvens. |
| Grão e vinheta | sutis | Reforçam o ar de época. |
| Color grading | levemente quente de dia, frio à noite | Saturação alta, contraste médio. |

Regras:

- O filtro retrô é **o mesmo para todo o jogo**; não mude a intensidade por área sem motivo de design.
- HUD, menus, legendas e texto ficam fora da pixelização (renderizados por cima, na resolução nativa).
- Precisa ser determinístico e local: nada do pós-processamento afeta o gameplay ou passa pela rede.

### Personagens, inimigos e equipamentos

- Protagonista e NPCs: proporções heroicas levemente estilizadas, roupas de tecido e couro com peças de latão.
- Armas e armaduras: fantasia medieval com toques steampunk (engrenagens, caldeirinhas, tubos), e armas de éter
  com filete azul emissivo, seguindo a espada da logo.
- Inimigos (goblins, orcs etc.): silhuetas exageradas e fáceis de ler; cores próprias que contrastem com o verde do cenário.
- Bosses: maiores, com um elemento visual marcante (brilho, peça mecânica, cor única) que guie o olhar.
- Referências conceituais em `Docs/` (protagonista, armaduras, armas de éter, goblins, mercador, ferreira, vila hub).

### Ambientes

- **Mundo aberto natural:** campos, florestas, colinas e rochedos, com ruínas mágicas antigas (arcos, rotundas, obeliscos rúnicos).
- **Camada steampunk:** torres de relógio, pontes de ferro, caldeiras, dutos de vapor e máquinas abandonadas sobre as ruínas.
- **Vila hub:** acolhedora, iluminada, com forja, mercador e fogueira como centro.
- **Masmorras e áreas de boss:** mais escuras e frias, com éter e fogo como luz principal.
- Composição: caminhos claros que guiam o jogador, marcos visíveis à distância (torres, domos), vegetação emoldurando a cena.

### Desempenho

- O estilo low poly + baixa resolução existe também para garantir FPS estável no multiplayer.
- Use LOD e culling na vegetação; a neblina de distância deve cobrir a troca de LOD.
- Prefira shaders simples (unlit/toon) e poucas luzes dinâmicas com sombra.

### Não faça

- Realismo fotográfico, PBR com texturas escaneadas ou alta densidade de polígonos.
- Pixelização ou wobble tão fortes que atrapalhem ler um ataque inimigo.
- Sombras pretas puras ou cenas acinzentadas e dessaturadas como padrão.
- Steampunk genérico "marrom e cinza": o metal é acento sobre um mundo colorido.
- Pixelizar a interface.
