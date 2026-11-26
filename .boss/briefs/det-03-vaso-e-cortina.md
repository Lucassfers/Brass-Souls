# det-03 — floreira com vida (madeira e terra texturizadas, planta viçosa) e cortina com caimento

Leia antes `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar, hera intocável).

## Reclamação do usuário (literal, resumida)
"O vaso é reto, plano, sem vida, tudo reto. Não tem textura de madeira, é uma cor reta. A parte de cima que devia ser terra não dá
pra identificar. Tá tudo triste, tudo seco, textura nenhuma. A cortina ficou mal feita, sem vida."
Capturas atuais: `UIReview/Visual/det6-floreira-solta.png`, `det6-floreira-janela.png`, `det1-janela.png`.
Referência de arte: `Docs/vila_hub.png` (floreiras de tábuas com moldura e ferragem, flores vermelhas transbordando). Direção
(`design.md`): low poly com DETALHE PINTADO NA TEXTURA (128-512 px, filtro Point, pintado à mão, pouco ruído), cores vivas.

## Files
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`: `planter()`, cortinas em `window()`, helper novo de UV, linhas de `mat(...)`.
- Novo `Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vaso.py` -> em `Assets/Art/Models/Vilarejo/Materiais/`:
  `Vaso_Madeira.png` (256), `Vaso_Terra.png` (256), `Cortina_Tecido.png` (128), `Folha_Vaso.png` (atlas 2x2, 512).
  Mesmo estilo de `gerar_folha_hera.py` (numpy + PIL). As de cor (madeira, terra) já COM cor; tecido em tons de cinza (a cor vem do
  material); atlas de folha branco + alpha (como `Hera_Folha.png`).
- Copiar: os 6 FBX das casas e `SM_Floreira.fbx`. Renders/scripts em `.boss/det/` e `.boss/renders/det03-*.png`.

## 1. Texturas pintadas
- **Vaso_Madeira**: 4 tábuas horizontais por tile, cada uma com tom próprio (mel/castanho quente, variação ±8%), veios longos
  ondulados mais escuros, 1-2 nós, fresta escura de 2 px entre tábuas, filete claro de 1 px na borda de cima de cada tábua, cantos
  levemente gastos. Repete na horizontal sem emenda.
- **Vaso_Terra**: terra escura úmida (marrom-chocolate), torrões arredondados mais claros, pedrinhas cinza-azuladas, raizinhas finas,
  pontinhos de musgo verde. Repete nos dois eixos.
- **Cortina_Tecido**: faixas verticais suaves de luz/sombra (pregas), barra inferior mais escura com um bordado simples (pontos/arabesco
  claro), trama sutil. Cinza médio-claro para multiplicar pela cor.
- **Folha_Vaso** (2x2): folha redonda recortada de gerânio; tufo de folhinhas ovais; folha em coração; raminho pendente com 5 folhinhas.

## 2. UV de caixa
Helper `uv_box(obj, tile_m)`: para cada face, projeta pelo eixo dominante da normal LOCAL do objeto (antes de rotacionar/mover) e
grava UV = coordenada em metros / tile_m. Use nas tábuas (tile_m 0.5, veio ao longo do comprimento da tábua, deslocamento aleatório do
RNG local por tábua) e na terra (tile_m 0.4).

## 3. Floreira (`planter`, todas: janela, Casa da Roda, solta)
- **Forma de caixa de tábuas, nada de bloco**: cada parede = 3 tábuas horizontais separadas (fresta de 6 mm, espessura 0.035,
  inclinação aleatória ±1°, comprimento ±1 cm); 4 esteios de canto 0.05 x 0.05 um pouco mais altos que as paredes; aro de tábua em
  volta do topo saindo 1.5 cm para fora; caixa 3 cm mais larga em cima que embaixo; na solta, 2 pés; cinta de ferro rebitada no meio
  da frente; mantenha cantoneiras de latão e mãos-francesas das de parede. Material novo `MadeiraVaso` (com `uv_box`).
- **Terra de verdade**: superfície em grade (8 x 4) 3 cm abaixo do aro, com montinhos (2-5 cm) por ruído suave, material novo
  `TerraVaso` (com `uv_box`). Ela tem de aparecer entre as plantas.
- **Planta viçosa, não "capacete"**: 3-5 touceiras ao longo da caixa (alturas diferentes 0.18-0.35, silhueta recortada), folhas do
  atlas `Folha_Vaso` em material novo `FolhasVaso` (lista própria -> filho `SM_<modelo>_FolhasVaso`, mesma técnica de normais/
  `LumpOcclusion` das folhas atuais); muitos pendentes (5-9 por metro, 0.2-0.6 m) com folhas do raminho e algumas flores; flores em
  grupos de 3-7 da mesma cor (como plantio de verdade), parte delas em hastes acima das folhas (0.05-0.12), cor dominante forte por
  caixa (vermelho, roxo, rosa ou amarelo) + brancas. Nada de flor isolada perdida.
- Em RUIN: metade das folhas, poucas flores, uma ou outra tábua faltando/caída.

## 4. Cortinas (`window`, quando `curtains=True`)
- Cada lado = painel com PREGAS: malha com 7 colunas x 6 linhas; profundidade das colunas em onda (amplitude 0.012-0.02); largura do
  painel em ampulheta (cheia em cima, franzida no laço a ~60% da altura, abrindo embaixo); barra inferior. UV u = largura, v = altura.
- Varão de latão no topo do vidro com 2 pontas em bola; laço de latão no ponto franzido; bandô curto (faixa recortada em ondas)
  sobre o varão.
- Materiais `Cortina`, `CortinaAzul`, `CortinaVerde` passam a usar `Cortina_Tecido` (o Claude liga na Unity); cores mais ricas:
  vinho (0.62, 0.12, 0.18), azul royal (0.18, 0.28, 0.66), esmeralda (0.10, 0.46, 0.32).

## Checagens
RANDSTATE igual nos 27 modelos. Renders EEVEE (com as texturas e alpha clip, filtro Closest), ANTES|DEPOIS, em `.boss/renders/det03-*.png`:
floreira solta de 3/4 e de cima, floreira de janela de frente a 2 m, janela com cortina de frente a 1.5 m. Olhe os seus renders com
olho crítico contra `Docs/vila_hub.png` antes de terminar; se parecer bloco liso, refaça.

## Done when
RANDSTATE igual; os 7 FBX copiados; texturas e gerador novo criados; renders gerados. Relatório: arquivos, tris antes -> depois, nomes
exatos dos materiais novos (para o remap na Unity).
