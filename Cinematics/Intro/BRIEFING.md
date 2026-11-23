# Cinemática de introdução — Briefing (Brass Souls)

Documento de consulta da abertura ilustrada. A **Parte A** é a conversa com o ChatGPT copiada na íntegra (fonte original, não editar).
A **Parte B** é o que foi conferido no projeto e as decisões tomadas a partir disso. A **Parte C** é o progresso.

Salvo em 2026-11-22.

---

## Parte A — Conversa original com o ChatGPT (íntegra)

### A.1 Resumo inicial do ChatGPT

> Pronto, fechei uma proposta de abertura ilustrada, cores vivas, aquarela, steampunk, sem estética sombria. Roteiro de 55 segundos, seis cenas. Primeira: céu claro com nuvens e engrenagens ao fundo; cidade fantástica floresce com energia do Éter, câmera segue engrenagens até um mecanismo estranho, tinta se espalha e revela algo despertando, figura solitária observa um caminho até uma grande construção, a ilustração vira entrada de uma catedral industrial e some, título BRASS SOULS e corta pro gameplay. Ferramentas: usa o Blender que tu já tem e adiciona o Kdenlive pra montagem. Se quiser testar animação traço por traço, dá pra experimentar o repositório Whiteboard Video Engine com a integração dele pro Codex, mas só depois de um protótipo de 8 segundos pra validar o estilo. E aqui vai o prompt pra mandar pro Claude, já pensando nele usando o Codex pra tarefas técnicas. Copia ele inteiro, tá? Você atuará como diretor técnico e artístico de uma cinemática de introdução para o jogo Brass Souls. Seu objetivo é planejar, produzir e integrar uma abertura cinematográfica ilustrada de

Para o Brass Souls, eu seguiria uma direção de fantasia ilustrada, colorida e steampunk, como um livro de lendas cujas pinturas ganham vida.

A diferença é importante: seu jogo pode ter mistério, perigo e momentos tensos sem precisar de uma estética predominantemente escura. A abertura também não precisa copiar o 3D low poly do gameplay.

### A.2 — 1. O que você precisa baixar

Como você já utiliza Blender e tem uma RTX 4060 Ti de 8 GB, eu começaria com estas ferramentas:

| Ferramenta | Para que serve | Necessária? |
|---|---|---|
| Blender | Movimentos de câmera, animações em camadas e efeitos | Sim, já possui |
| Kdenlive | Montagem final, narração, música e transições | Recomendo |
| Krita | Preparar e separar as ilustrações em camadas | Opcional |
| Krita AI Diffusion | Gerar e editar ilustrações com IA | Opcional |
| Whiteboard Video Engine | Revelar desenhos traço por traço | Vale testar |

O Kdenlive é gratuito, funciona no Windows e possui ferramentas de animação por quadros-chave e máscaras. O Krita AI Diffusion também pode funcionar localmente na sua placa, embora exija baixar modelos adicionais. KDE Applications

**O repositório que eu testaria com o Codex**

Encontrei um projeto particularmente interessante:

Whiteboard Video Engine

Ele consegue transformar ilustrações e desenhos em animações nas quais os traços vão aparecendo progressivamente.

Existe até uma integração própria:

Codex Whiteboard Video Skill

Entre os estilos disponíveis estão inked-storybook, ink-wash-minimal e emotional-watercolor-sketch. Também é possível ocultar a mão que desenha. Isso permitiria testar uma abertura com aparência de pintura surgindo no papel. GitHub

É um projeto relativamente pequeno, então não dá para garantir que produzirá a qualidade desejada sem testes.

Minha escolha: gerar as ilustrações primeiro, testar esse repositório em uma cena curta e usar o Blender para dar profundidade e movimentos cinematográficos.

Não instalaria FramePack nem Wan 2.2 neste primeiro momento. Para a abertura que você descreveu, eles acrescentariam processamento e complexidade sem necessariamente melhorar o resultado.

### A.3 — 2. Roteiro inicial — Brass Souls

Título provisório: **O Despertar do Éter**

Duração: aproximadamente 55 segundos.

Direção artística: ilustrações de fantasia em papel texturizado, com traços de tinta e aquarela. Paleta variada de azul, verde, turquesa, dourado e cobre, preservando luminosidade e contraste.

Este roteiro é uma proposta criativa, não uma definição oficial da lore. O Claude deverá conferir a documentação do projeto antes de fixar acontecimentos ou personagens.

| Tempo | Cena | Narração |
|---|---|---|
| 0–9 s | Uma pintura revela uma cidade fantástica, com torres, pontes e engrenagens gigantescas. | “Dizem que o Éter mudou para sempre o destino deste mundo.” |
| 9–18 s | As ruas ganham vida. Máquinas funcionam, pessoas caminham e a cidade floresce. | “Com ele, cidades floresceram, máquinas ganharam vida, e o impossível deixou de ser sonho.” |
| 18–28 s | A câmera acompanha engrenagens até revelar um mecanismo antigo e desconhecido. | “Mas, por trás de cada conquista, havia perguntas que ninguém ousava responder.” |
| 28–37 s | O mecanismo volta a funcionar. A tinta se espalha, revelando uma presença misteriosa. | “Até que uma antiga engrenagem tornou a girar... e algo adormecido despertou.” |
| 37–47 s | Uma figura solitária observa um caminho que leva a uma grande construção. | “Agora, estradas esquecidas levam a um lugar onde passado e futuro se encontram.” |
| 47–55 s | A ilustração se transforma na entrada de uma catedral industrial. O desenho desaparece lentamente. | “E uma nova história está prestes a começar.” |

Tela final: BRASS SOULS.

Depois, uma transição para o gameplay.

O roteiro apresenta um começo, um conflito e o início da jornada. Para atender à sugestão do professor, o desenvolvimento deve acontecer durante a demo, com um desfecho após o chefe. Assim, a abertura não precisa resolver toda a história.

### A.4 — 3. Prompt para enviar ao Claude

O prompt abaixo já considera que o Claude poderá delegar implementação e automações ao Codex.

Copie o conteúdo completo:

```text
Você atuará como diretor técnico e artístico de uma
cinemática de introdução para o jogo Brass Souls.

Seu objetivo é planejar, produzir e integrar uma
abertura cinematográfica ilustrada de aproximadamente
55 segundos.

Você pode utilizar o Codex para programar ferramentas,
automatizar renderizações, criar scripts e implementar
a reprodução do vídeo na Unity.

CONTEXTO DO JOGO

Brass Souls é um soulslike 3D desenvolvido na Unity,
com direção artística anime estilizada, low poly e
elementos steampunk.

IMPORTANTE:

O jogo NÃO possui uma estética visual predominantemente
dark fantasy.

Embora tenha mistério, perigos e momentos tensos,
seu visual utiliza cores vivas, iluminação estilizada
e uma linguagem de fantasia próxima à de RPGs anime.

Não transformar a direção artística em algo parecido
com Darkest Dungeon.

Não aplicar um filtro geral laranja, marrom ou escuro.

Não confundir soulslike com obrigação de uma
estética sombria.

A cinemática de introdução terá identidade visual
própria, diferente dos gráficos 3D do gameplay.

DIREÇÃO ARTÍSTICA DA CINEMÁTICA

Quero uma introdução semelhante a um livro antigo
de lendas que ganha vida.

Características:

- Ilustrações desenhadas à mão.
- Traços de tinta surgindo progressivamente.
- Pintura em aquarela e tinta sobre papel.
- Texturas de pergaminho e papel artesanal.
- Paleta de cores rica e harmoniosa.
- Azul, turquesa, verde, dourado e cobre.
- Elementos de fantasia e steampunk.
- Engrenagens, arquitetura fantástica e máquinas.
- Sombras localizadas, sem escurecer a imagem inteira.
- Animação delicada e cinematográfica.
- Profundidade criada por camadas de ilustração.
- Movimentos suaves de câmera.
- Transições orgânicas entre pinturas.

Não utilizar elementos culturais japoneses
específicos, como templos, samurais ou caligrafia
japonesa.

A referência é a TÉCNICA de pintura e animação,
não a temática japonesa.

A abertura também não deve ser uma sequência
de imagens estáticas com simples fade.

Quero que a imagem pareça ganhar vida.

DOCUMENTAÇÃO E LORE

Antes de começar:

1. Investigue a documentação existente de Brass Souls.
2. Identifique a história oficial, o Éter, os personagens,
   o conflito principal e os acontecimentos relevantes.
3. Identifique o ponto onde a demo começa.
4. Não invente informações contraditórias.
5. Caso a lore esteja incompleta, mantenha os elementos
   provisórios separados dos fatos confirmados.
6. Preserve os acontecimentos importantes já definidos.

ROTEIRO PROVISÓRIO

Duração aproximada: 55 segundos.

Cena 1:
Uma cidade fantástica surge progressivamente
através de traços de tinta.

Narração:
"Dizem que o Éter mudou para sempre o destino
deste mundo."

Cena 2:
Engrenagens, ruas, habitantes e máquinas
ganham vida em uma composição colorida.

Narração:
"Com ele, cidades floresceram, máquinas ganharam
vida, e o impossível deixou de ser sonho."

Cena 3:
A pintura revela um mecanismo antigo e misterioso.

Narração:
"Mas, por trás de cada conquista, havia perguntas
que ninguém ousava responder."

Cena 4:
O mecanismo volta a funcionar.
A tinta revela algo despertando.

Narração:
"Até que uma antiga engrenagem tornou a girar...
e algo adormecido despertou."

Cena 5:
Uma figura observa um caminho em direção
a uma construção monumental.

Narração:
"Agora, estradas esquecidas levam a um lugar
onde passado e futuro se encontram."

Cena 6:
A construção é revelada.
A imagem se transforma em uma última pintura.

Narração:
"E uma nova história está prestes a começar."

Surge o título BRASS SOULS.

IMPORTANTE:
Adapte o roteiro após consultar a lore oficial.

IMPLEMENTAÇÃO TÉCNICA

Máquina disponível:

- Windows 11.
- NVIDIA RTX 4060 Ti, 8 GB VRAM.
- 32 GB RAM.
- Blender.
- Unity.
- Codex.

Formato final:

- 1920x1080.
- 16:9.
- 30 FPS.
- MP4 H.264.
- Aproximadamente 55 segundos.

ETAPA 1 — INVESTIGAÇÃO

Utilize o Codex para verificar:

- Versão instalada do Blender.
- Python disponível.
- FFmpeg disponível.
- Ferramentas de imagem e vídeo existentes.
- Estrutura do projeto Unity.
- Documentação do jogo.

Não reinstale ferramentas que já funcionam.

ETAPA 2 — PIPELINE DE ILUSTRAÇÃO

Avalie o uso de imagens produzidas por IA.

Se houver um gerador de imagens disponível,
prepare imagens com direção artística consistente.

Se não houver, não finja que imagens foram geradas.

Nesse caso, produza prompts individuais para cada
ilustração e prepare a estrutura para importá-las.

Cada imagem deverá ter:

- Composição 16:9.
- Uma linguagem artística consistente.
- Elementos visuais próprios da cena.
- Paleta de cores planejada.
- Possibilidade de separação em camadas.

Priorize imagens com espaço para movimento
de câmera e animação.

ETAPA 3 — ANIMAÇÃO

Investigue este repositório:

https://github.com/gnipbao/whiteboard-video-engine

E sua integração para Codex:

https://github.com/gnipbao/codex-whiteboard-video-skill

Avalie os estilos:

- inked-storybook
- ink-wash-minimal
- emotional-watercolor-sketch

Faça um teste de uma única cena curta.

A animação NÃO deve exibir uma mão humana desenhando.

Os traços devem surgir naturalmente.

Se o resultado parecer uma apresentação de
quadro branco, abandone essa abordagem.

Como alternativa, utilize o Blender.

Implemente, preferencialmente com scripts Python:

- Câmera ortográfica.
- Ilustrações organizadas em camadas.
- Animação de posição e escala.
- Parallax suave.
- Máscaras para revelar desenhos.
- Animação de elementos individuais.
- Transições baseadas em tinta.
- Pequenos movimentos ambientais.

Evite efeitos exagerados e movimentos artificiais.

Não dependa exclusivamente de IA de vídeo.

ETAPA 4 — PROTÓTIPO

Antes de renderizar a abertura inteira:

1. Produza uma cena de aproximadamente 8 segundos.
2. Utilize uma ilustração real, se disponível.
3. Demonstre o efeito de desenho surgindo.
4. Aplique movimento suave de câmera.
5. Renderize um MP4 de teste.
6. Verifique o resultado.
7. Corrija problemas técnicos encontrados.

Não descreva um teste como concluído sem
ter produzido seu arquivo de saída.

ETAPA 5 — PRODUÇÃO

Após validar o pipeline:

- Prepare as seis cenas.
- Crie uma composição editável.
- Padronize as transições.
- Mantenha consistência nas ilustrações.
- Adicione marcações para narração.
- Prepare espaço para música e efeitos sonoros.
- Renderize o vídeo final.

Se não houver sintetizador de voz configurado,
prepare o roteiro e os arquivos necessários
para adicionar a narração posteriormente.

Não utilize músicas ou vozes sem licença
adequada para distribuição.

ETAPA 6 — UNITY

Investigue a estrutura da Unity e implemente
a reprodução da abertura com VideoPlayer.

Requisitos:

- Reproduzir antes do início do gameplay.
- Permitir pular a introdução.
- Tratar o término do vídeo.
- Evitar transições duplicadas.
- Evitar tela preta permanente.
- Manter compatibilidade com o Input System existente.
- Não prejudicar o sistema de save ou menus.

Não substituir cenas ou arquivos importantes
sem necessidade.

ESTRUTURA DE ENTREGA

Organize os resultados em uma pasta dedicada:

Cinematics/Intro/

Inclua:

- Roteiro.
- Storyboard.
- Prompts das ilustrações.
- Imagens geradas ou importadas.
- Scripts de animação.
- Projeto editável do Blender.
- Prévia renderizada.
- Vídeo final, quando possível.
- Scripts necessários para Unity.
- README com instruções de execução.

REGRAS IMPORTANTES

Não alterar a estética estabelecida.

Não inventar lore oficial.

Não afirmar que arquivos foram gerados
sem realmente gerá-los.

Não instalar modelos enormes sem justificar
a necessidade.

Priorizar qualidade visual e controle artístico.

Utilizar o Codex para tarefas técnicas
e automações quando isso for útil.

Comece pela análise do ambiente e da
documentação e depois construa o protótipo
da primeira cena.

Quero uma abertura de fantasia ilustrada,
e não uma cinematográfica 3D tradicional.
```

### A.5 — 4. Prompt-base para as ilustrações

Se o Claude tiver acesso a uma ferramenta de geração de imagens, este é o direcionamento que eu usaria como base para todas as cenas:

```text
Hand-painted fantasy storybook illustration,
elegant ink linework, delicate watercolor pigments,
rich yet harmonious color palette, parchment-inspired
paper texture, whimsical fantasy architecture,
subtle steampunk machinery, intricate brass gears,
copper accents, turquoise, azure blue, sage green
and warm golden highlights.

Beautiful illustrated fantasy world, expressive
hand-drawn details, soft luminous atmosphere,
balanced contrast, refined composition.

A magical illustrated manuscript brought to life,
suitable for a cinematic fantasy game prologue.

16:9 widescreen composition.

Avoid: photorealism, 3D game screenshots,
excessively dark environments, horror imagery,
monochromatic brown palette, overwhelming orange
lighting, Japanese cultural motifs, anime screenshots,
text, watermarks.
```

Esse prompt define a linguagem visual, não o conteúdo de cada cena. O Claude deverá acrescentar os personagens, lugares e acontecimentos conforme o roteiro e a documentação.

### A.6 — 5. Como eu executaria

Eu dividiria o trabalho em três etapas práticas.

Primeiro: gerar uma única ilustração da cidade do Brass Souls, em estilo de pintura narrativa. Ela será a referência visual da abertura inteira.

Segundo: pedir ao Claude e ao Codex que façam essa ilustração surgir progressivamente, com movimentos leves de câmera, revelação dos traços e pequenos elementos animados.

Terceiro: quando essa cena estiver convincente, produzir as demais e integrar o resultado à Unity.

A vantagem é que você não precisa investir tempo renderizando 55 segundos antes de descobrir se gostou do resultado.

E eu daria prioridade à qualidade das ilustrações. Uma pintura bonita, com animações simples e bem dirigidas, pode funcionar muito melhor do que um vídeo inteiramente gerado por IA, cheio de movimentos inconsistentes.

Para o Brass Souls, esse formato ainda tem outra vantagem: ele cria uma identidade narrativa própria, sem competir com o visual anime e low poly do jogo.

---

## Parte B — Conferido no projeto (fatos) e decisões

### B.1 Lore confirmada (fontes no repositório)

Fonte: `docs/documentacao.md` (GDD) e textos serializados no `StoryDirector` da `Scene_World_02`.

- **Éter Negro**: substância instável que alimenta máquinas, amplifica magia e **corrompe e rouba almas**. Visual: fumaça escura + brilho azul arcano (`#4D94FF` → ciano `#D1F0FF`).
- **Ordem do Vapor Arcano**: facção de uma **cidade tecnologicamente mais avançada** (engenharia, vapor, manipulação do Éter). Apoia o protagonista.
- **Inimigo principal ("o Mestre")**: domina o Éter Negro, controla os goblins e rouba almas. Aparência ainda não definida.
- **Protagonista** (sem nome) e **irmã** (sem nome): vilarejo atacado por goblins; a alma da irmã foi levada.
- **Início da demo** ("A Colheita de Pedraluz"): a manhã seguinte ao ataque. Cartão de abertura dentro do jogo:
  1. "Na noite passada, os goblins desceram sobre Pedraluz com correntes e lanternas de Éter Negro."
  2. "Não levaram ouro. Levaram almas."
  3. "Seus vizinhos ainda andam pelas ruas, vazios, movidos pelo Éter."
  4. "E sua irmã não está entre eles."
- **Final da demo**: Gorvak, o Guardião Acorrentado, é derrotado; as almas da vila se libertam, mas a da irmã foi levada "ao norte" para o Mestre.

### B.2 Direção de arte (fonte: `design.md`, seção "Direção de arte — mundo e personagens")

O GDD diz "fantasia sombria", mas a direção consolidada do `design.md` vale sobre ele: mundo **colorido e luminoso** (BotW/Genshin), latão/bronze + éter azul como assinatura, sombras coloridas (nunca pretas), **proibido dominante laranja/sépia**. À noite a paleta esfria (azul/violeta), com fogo e éter como fontes de cor. Isso bate com o pedido do ChatGPT.

### B.3 Conflitos entre o roteiro do ChatGPT e a lore

| Roteiro do ChatGPT | Problema | Decisão |
|---|---|---|
| "o Éter" | O nome oficial é **Éter Negro** | Usar "Éter" na abertura poética e "Éter Negro" quando for o perigo |
| "antiga engrenagem... algo adormecido despertou" | Não existe na lore | Trocar pelo fato confirmado: o Éter Negro rouba almas e alguém o domina (o Mestre) |
| Catedral industrial no fim | Não existe; a demo começa em Pedraluz | Terminar na vila de Pedraluz, que emenda com o cartão do jogo |
| "uma nova história está prestes a começar" | Genérico | Fechar no sobrevivente diante da vila → título → cartão "Na noite passada..." |

### B.4 Roteiro adaptado (proposta — sujeita a aprovação)

Elementos marcados **[provisório]** não estão na documentação e são só visuais.

| Tempo | Cena | Imagem | Narração |
|---|---|---|---|
| 0–9 s | 1. A cidade | Cidade da Ordem do Vapor Arcano surge em traços de tinta: torres de latão, pontes, engrenagens, céu azul | “Dizem que o Éter mudou para sempre o destino deste mundo.” |
| 9–18 s | 2. O florescer | Ruas vivas, dirigíveis/vapor, máquinas brilhando em azul de éter | “Com ele, cidades floresceram, máquinas ganharam vida, e o impossível deixou de ser sonho.” |
| 18–28 s | 3. O preço | Câmera desce por tubulações até um veio de Éter Negro; fumaça escura com brilho azul envolve pequenas almas luminosas | “Mas o Éter Negro cobrava um preço que ninguém ousava dizer em voz alta: ele devorava almas.” |
| 28–37 s | 4. O Mestre | A tinta se espalha do centro como mancha de nanquim e forma a **silhueta de algo enorme** (sem rosto nem espécie reconhecível; só olhos e correntes de éter azul) sobre o acampamento goblin ao crepúsculo violeta. Decisão do usuário em 22/11/2026: não revelar o goblin Mestre na abertura (`L2_master.png` preservado; a cena usa `L2_silhouette.png`) | “E alguém aprendeu a dominá-lo... e a colher almas com mãos de goblins.” |
| 37–47 s | 5. Pedraluz | Vila simples no vale ao entardecer (azul/violeta, não escuro); lanternas azuis de Éter Negro descem as montanhas | “Longe das grandes cidades, a pequena Pedraluz dormia sem saber o que descia das montanhas.” |
| 47–55 s | 6. O sobrevivente | Amanhecer; o protagonista de costas (referência oficial `docs/protagonista_modelo.png`) diante da estrada para o norte; a pintura se dissolve no papel | “Quando o dia nasceu, restava alguém para ir atrás do que foi levado.” → **BRASS SOULS** |

Visuais do Mestre e do protagonista deixaram de ser provisórios: o GDD (seção 12.5) traz as duas imagens como referência oficial.

Depois do título, o jogo segue normal e o cartão "Na noite passada..." do `StoryDirector` continua a história.

### B.5 Regras do projeto que valem aqui

- Implementação via Codex (`codex exec -m ...`); o Claude planeja e revisa.
- Branch própria saindo da `dev` (`feat/cinematica-de-introducao`); nada de commit/push sem pedido.
- Não instalar pacotes/ferramentas sem autorização; não alterar cenas/prefabs sem necessidade.
- Não usar música ou voz sem licença; não fingir que algo foi gerado.

---

## Parte C — Progresso

- [x] Briefing salvo (este arquivo).
- [x] Lore e direção de arte conferidas (Parte B).
- [x] Etapa 1 — ferramentas: Blender 5.3 (`D:\Steam\steamapps\common\Blender\blender.exe`, sem PATH), FFmpeg 9.0.2, Python 3.14 (Pillow/numpy), Codex 0.169 com `image_generation`. Sem Kdenlive/Krita (não necessários). O FFmpeg não é acessível de dentro do sandbox do Codex: o Codex gera PNGs e o Claude codifica.
- [x] Etapa 2 — ilustrações geradas pelo `image_generation` do Codex, em camadas (fundo opaco + recortes transparentes); prompts em `illustrations/sceneNN/prompts.md`. Lição: não usar uma cena como referência de estilo para outra (o conteúdo vaza).
- [x] Etapa 3 — Whiteboard Video Engine testado (instalado isolado em `D:\Tools\whiteboard-video-engine`, autorizado pelo usuário): traço a traço funciona, mas parece esboço técnico em quadro branco e levou ~11 min por 8 s → **abandonado**. Escolhido o Blender.
- [x] Etapa 4 — protótipo de 8 s: `renders/prototype_scene01.mp4` (Blender, EEVEE, câmera ortográfica, tinta → aquarela por máscara de ruído, parallax). Ajustes pedidos: papel sob a tinta e borda do céu sem manchas cinzas.
- Áudio: o vídeo sai sem som; na Unity a música do menu (`TitleScreenMusic`) segue tocando. Narração = texto na tela em Cinzel (OFL) + `.srt`; voz gravada pode entrar depois.
- Unity: tocar só em **Novo Jogo**, entre `AttemptToCreateNewGame()` achar slot livre e `LoadWorldScene()`.
- [x] Etapa 5 — seis cenas + título renderizados (1.830 quadros, ~19 min de render). Vídeo final: `renders/final/BrassSouls_Intro.mp4` (61 s, com legendas) e `BrassSouls_Intro_textless.mp4` (sem texto, para quando houver voz gravada).
- [~] Etapa 6 — Unity: `Assets/Scripts/Cinematics/IntroCinematicPlayer.cs` + 9 chamadas em `WorldSaveGameManager.AttemptToCreateNewGame()`; vídeo em `Assets/StreamingAssets/Cinematics/BrassSouls_Intro.mp4` (CRF 23, sem B-frames, 59 MB). Compila sem erros; overlay, primeiro quadro, timeout e fallback verificados em Play Mode. **Pendente:** ver o vídeo avançando no Editor com foco (no teste remoto pelo MCP o VideoPlayer ficou parado no quadro 0, inclusive com vídeos de teste mínimos).
