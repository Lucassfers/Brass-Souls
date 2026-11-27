# Texturas pintadas pincelada por pincelada (branch feat/texturas-pinceladas)

Referência: reels do yorusdevs ("painted stroke by stroke" e "watercolor look").
Decisões do usuário (27/11/2026): estilo DENSO (vídeo 1: milhares de pinceladas, cerdas visíveis),
escopo vilarejo + resto do mundo, 3 variações (A/B/C) para paredes, madeira e telhado das casas.

Regras da técnica:
- Cada pincelada é um número (início x,y em metros, ângulo, comprimento, largura, cor); o motor de pincel pinta.
  Sem ruído, sem gradiente, sem blur.
- Pincel chato: corpo sólido + fios finos por cima que começam e param ao acaso (pontas de cerda).
- Uma família de cor por material; vizinhas a 1-2 degraus de valor + leve desvio de matiz, nunca salto.
  Escuro puxa para frio/lavanda (sombra fria do design.md), claro puxa para quente.
- Lavanda só onde a luz não chega (frestas, juntas), bem de leve.
- Na mesma face, quase todas as pinceladas na mesma direção; algumas curtas atravessadas.
- Risco conhecido: contraste/forma demais vira "camuflagem"/"hambúrguer". Medir desvio de luminância.

| # | Brief | Modelo | Depende | Estado |
|---|-------|--------|---------|--------|
| 01 | pincel-01-motor (+01b correção: pincel chato assimétrico, SS=1, contraste baixo) | sol | - | ok, demo aprovado |
| 02 | pincel-02-capturas-antes (Unity, só leitura da cena) | terra | - | ok (UIReview/Visual/pincel_antes_*) |
| 03 | pincel-03-vila (+03b esboço: recolor sobre a versão antiga, veio em V, metais) | sol high | 01 aprovado | ok |
| 04 | pincel-04-unity-vila (import, materiais B/C, variantes nas casas da World_02) | terra | 03 | ok |
| 05 | pincel-05-mundo (+05b esboço) | sol | 01 aprovado | ok |
| 06a | capturas antes de cidadela/portão/árvore | terra | - | ok |
| 07 | normais de tudo + texturas dos Marcos + casca | sol | 03b | ok |
| 08 | shaders: _BARK_MAP (Anime Foliage) e _OBJECT_SPACE (World Triplanar Lit) | astra | - | ok |
| 09 | aplicar na Unity (normais, M_Marco_* triplanar + remaps, tronco) | sol | 07, 08 | ok |
| 06 | capturas depois | Claude (cota do Codex acabou) | 09 | ok (UIReview/Visual/pincel_depois_*) |

Lição: repintar, não achatar. Pinceladas soltas por cima apagaram o desenho aprovado (manchas, nós, tijolos);
o que funcionou foi usar a textura antiga como esboço (recolor) e deixar cada pincelada pegar a cor dela.
