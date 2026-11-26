# tex-01 — texturas pintadas do vilarejo (gerador numpy + PIL)

Leia antes `.boss/briefs/tex-00-contexto.md` (regras, tabela de materiais, direção de arte). Olhe `Docs/vila_hub.png`, as capturas
`UIReview/Visual/tex-antes-0*.png` e o estilo de `Fonte~/gerar_texturas_vaso.py` / `Materiais/Vaso_Madeira.png` (aprovado).

## Files (só estes)
- Novo `Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py` (python 3 + numpy + PIL, determinístico, seeds fixas;
  `python gerar_texturas_vila.py` gera tudo; `python gerar_texturas_vila.py Reboco Telhado` gera só esses).
- Saída: os 20 PNG da tabela em `Assets/Art/Models/Vilarejo/Materiais/` (RGB, sem alpha, exatamente o tamanho da tabela).
- Revisão: `.boss/tex/` (folhas de contato). NÃO mexa em nenhum outro arquivo (nem no gerar_vilarejo.py, nem em .meta, nem na Unity).

## Regras de pintura (valem para todas)
- Leitura em 3 níveis: FORMAS GRANDES (tábuas/veios, placas de reboco, telhas, facetas de pedra) > detalhe médio (rachaduras, nós,
  lascas, manchas) > pontinhos esparsos. Nada de ruído por pixel acima de ±2% de luminância. Bordas limpas, sem blur borrado.
- 3-5 tons por material, com variação de matiz: sombra mais fria (azul/verde), luz mais quente. Nada de preto puro (mín. 15% lum.).
- Cor média final dentro de ±5% de luminância da cor alvo da tabela; saturação pode subir até +15% (as cores atuais estão lavadas).
- Contraste moderado: reboco e pedra são superfícies grandes e têm de continuar limpas e claras (anime), com detalhe visível de perto.
- 100% tileável (ruído periódico / formas desenhadas com wrap). Nenhuma mancha grande única que denuncie a repetição.
- Sem laranja dominante em nenhuma.

## Especificação por textura
- **Reboco**: reboco creme pintado; manchas largas e suaves (2-3 tons, ±4%) com leve direção de pincelada; 4-6 trincas finas
  (1 px, curtas, ramificadas); 2 descascados pequenos mostrando tijolinhos vermelho-tijolo dessaturado com rejunte (borda do
  descascado com filete claro de 1 px embaixo e linha de sombra de 1-2 px em cima, como espessura do reboco); poucos pontinhos de
  sujeira. Área de tijolo aparente <= 5%.
- **RebocoSujo** (ruína): mais cinza, mais trincas, 4-5 descascados maiores (~15% da área), escorridos verticais de fuligem
  (mais escuros embaixo de onde começam), manchas de umidade.
- **Madeira** (vigas do enxaimel; cada viga mostra só ~0.18 m da largura do tile): fibra vertical ondulada e densa (linhas a cada
  8-14 px, 2 tons mais escuras), faixas mais claras, 1-2 nós elípticos com anéis, 2-3 rachas finas ao longo da fibra. SEM emendas de
  tábua (as peças já são geometria).
- **MadeiraClara**: mesma lógica, tom mel claro.
- **MadeiraQueimada**: carvão em "couro de jacaré" (células 15-30 px alongadas na fibra), frestas quase pretas (mín. 15%),
  topo das células cinza-marrom levemente mais claro, poucos pontos marrom-avermelhados opacos (sem brilho).
- **Porta / PortaEscura**: madeira pintada de verde-azulado: fibra vertical visível sob a tinta (linhas sutis), desgaste mais claro
  em faixas, 3-5% de lascas de tinta irregulares mostrando madeira marrom por baixo. PortaEscura ~10% mais escura.
- **Tronco**: casca com sulcos verticais, cristas claras e fendas escuras, fibrosa.
- **Pedra** (cada pedra é uma peça; NÃO desenhe grade de blocos): superfície de pedra clara bege-acinzentada em facetas grandes
  pintadas (Voronoi de células ~60-90 px, chapado, ±5%), algumas lascas (amassado com borda clara de 1 px), pontinhos escuros
  esparsos, 3-4 pintinhas de líquen verde-pálido/amarelo bem pequenas.
- **PedraEscura**: mesma lógica, cinza-azulado.
- **Telhado** (ardósia azul): 4 fileiras de 64 px; cada fileira com ~6 telhas de largura levemente variável, desencontradas meia
  telha entre fileiras; cada telha com tom próprio (±6%) e gradiente suave (mais clara embaixo); borda de baixo de cada telha com
  1 px claro e, logo abaixo, 2 px de sombra fria na fileira de baixo; 1-2 cantos lascados por fileira; 1 tufinho de musgo verde
  por tile. Topo do PNG = cumeeira (ver tex-00).
- **Rejunte**: argamassa/areia bege-cinza, manchas suaves, pedrinhas de 2-4 px esparsas com 1 px de luz.
- **Terra**: terra batida dourada-marrom: manchas largas, pedrinhas cinza-azuladas com luz, poucas trincas, raros fiapos de capim.
- **Musgo**: tufos arredondados sobrepostos em 3 verdes, topo dos tufos mais claro, pontinhos amarelo-esverdeados.
- **Lona**: trama sutil (cruzado de 2 px, ±3%), 1 costura tracejada atravessando o tile, 2 manchas d'água bem suaves.
- **Folha / Folha2**: maciço de folhas pintadas (formas ovais/lanceoladas de 8-18 px sobrepostas em 3-4 verdes, borda de luz no
  lado de cima, vãos escuros esverdeados entre as folhas). Folha2 mais clara e amarelada.
- **Latao**: latão dourado com 1-2 faixas largas de reflexo pintadas (mais claras), manchas de oxidação mais escuras e esparsas,
  pouquíssimas pintas de pátina verde (<= 3%), alguns riscos finos.
- **Cobre**: cobre rosado com faixas de reflexo, pátina verde-azulada (verdete) em manchas (<= 8%).
- **Ferro**: cinza grafite com marcas de martelo (círculos suaves), pequenas manchas de ferrugem marrom-avermelhada (<= 5%),
  escorrido sutil.

## Checagem (obrigatória, você mesmo)
1. `.boss/tex/contato_tile.png`: cada textura repetida 2x2 (para ver emendas), ampliada com NEAREST para ~256 px por tile, com o nome.
2. `.boss/tex/contato_escala.png`: cada textura na escala do mundo lado a lado (mesma densidade em px/m da tabela) para conferir
   coerência de densidade entre materiais.
3. Imprima por textura: tamanho, cor média sRGB, diferença de luminância vs alvo, % de pixels abaixo de 15% de luminância.
Olhe as folhas de contato com olho de diretor de arte contra `Docs/vila_hub.png` e `Vaso_Madeira.png`. Se alguma parecer ruído,
cor chapada ou "foto", refaça antes de terminar.

## Relatório final (curto)
Arquivos criados; tabela da checagem 3; o que ficou fraco na sua opinião.
