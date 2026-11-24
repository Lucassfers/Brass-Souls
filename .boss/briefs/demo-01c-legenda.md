AUTORIZAÇÃO: há alterações locais do usuário; trabalhe sobre elas e só no arquivo listado.

Goal: A faixa de legenda está cobrindo os quick slots da HUD (canto inferior esquerdo, até ~20% da largura) e o corpo do jogador. Baixar e estreitar a faixa e melhorar o contraste do nome do falante.

Files: Assets/Scripts/Story/StoryUI.cs (só o trecho de criação das legendas no Awake e a cor padrão do falante)

Mudanças exatas:
- Faixa `Subtitles`: anchors de (.12,.12)-(.88,.31) para (.22,.03)-(.78,.18). Alfa do fundo de .45 para .55.
- `Speaker`: rect (.03,.74)-(.97,.97), tamanho 24.
- `Text`: rect (.03,.06)-(.97,.74), tamanho 30, com `enableAutoSizing = true`, `fontSizeMin = 22`, `fontSizeMax = 30` (só no texto da legenda, não no cartão).
- Cor padrão de `speakerColor`: de (201,164,106) para (232,201,140).

Rules: nada além disso muda. Nada de git. Não use ferramentas da Unity. Atenção: a cor do falante já está serializada na cena; não tente alterar a cena (o Claude ajusta depois).

Done when: `git diff --no-index` não se aplica (arquivo novo); mostre no fim as linhas alteradas do Awake.
