# ground-02-terra — melhorar a terra da estrada (estilo Genshin)

Autorizado trabalhar sobre a árvore suja; não toque em nada fora deste brief, sem git add/commit/checkout/reset.

A grama ficou aprovada: NÃO altere a geração da grama (Grass_Anime*). Mexa só na parte de terra ("Soil") de
`Assets/Art/Environment/Textures/generate_anime_textures.py` e regenere `Soil_Anime_*` e `Soil_Anime_B_*`
(mesmos nomes e .meta, não crie arquivos novos, não mexa em terrainlayers).

Problema: a terra atual parece areia de praia borrada: amarela demais, lisa, sem forma.
Quero estrada de terra batida pintada à mão como em Genshin (Mondstadt):
- Cor: marrom-terra quente e acolhedor, menos amarelo/saturado. Base ~(176,136,92), claros ~(206,170,120),
  sombras ~(138,100,66). Nada de cinza, nada de laranja forte.
- Forma: manchas médias (0,5–2 m) com bordas mais definidas (pinceladas planas sobrepostas, estilo cel/pintura,
  2–3 tons em degraus suaves), não só gradiente borrado.
- Detalhe: pedrinhas estilizadas espalhadas (umas 25–40 por tile de 8 m, 4–15 cm), cada uma com corpo claro
  acinzentado-quente, topo realçado e sombra escura embaixo à direita; alguns grupinhos de 2–3. Poucos risquinhos
  de trilha/sulco alongados e sutis numa direção principal.
- Variante B: mesma linguagem, outra seed, um pouco mais clara e com menos pedras.
- Normal: ainda suave, mas dar um leve relevo às pedrinhas (bumps pequenos), resto quase plano.
- Manter tileável (assert de seam passa), 512 px / 8 m.

Rode o script e confirme que as texturas foram regeneradas e as da grama ficaram idênticas (compare hash antes/depois).
