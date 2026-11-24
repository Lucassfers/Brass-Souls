# ground-01-genshin — textura do chão do terreno estilo Genshin

Autorizado trabalhar sobre a árvore suja (há alterações locais não relacionadas; NÃO mexa nelas, não faça git add/commit/checkout/reset).

## Objetivo
O chão do terreno da Scene_World_02 está feio. Quero o chão pintado à mão estilo Genshin Impact (Mondstadt):
grama do chão verde vivo e saturado com manchas grandes e suaves de tom (verde amarelado claro <-> verde médio),
pinceladas largas e discretas, quase sem detalhe miúdo; caminhos de terra dourada/ocre clara e quente (NÃO laranja
dominante, NÃO cinza), com bordas macias e poucas pedrinhas claras pintadas. Nada de facetas, ruído, pontilhado ou
"camuflagem". Normais quase planas.

## Arquivos
- Editar: `Assets/Art/Environment/Textures/generate_anime_textures.py` (já é um protótipo nessa direção; reaproveite `washes`/`dab`).
- Gerar: `Grass_Anime_Albedo/Normal.png`, `Soil_Anime_Albedo/Normal.png` (já existem, sobrescrever) e variantes novas
  `Grass_Anime_B_Albedo/Normal.png`, `Soil_Anime_B_Albedo/Normal.png` (outra seed, paleta levemente diferente: B da grama um pouco mais escura/fria, B da terra um pouco mais clara).
  Para os .meta das variantes B: copie o .meta da versão A correspondente trocando só o `guid` por um GUID novo (32 hex minúsculos).
- Trocar SOMENTE `m_DiffuseTexture` e `m_NormalMapTexture` (guid) em:
  - `Assets/Art/Environment/Terrain/Grass A.terrainlayer` -> Grass_Anime
  - `Assets/Art/Environment/Terrain/Grass B.terrainlayer` -> Grass_Anime_B
  - `Assets/Art/Environment/Terrain/Dirt A.terrainlayer` -> Soil_Anime
  - `Assets/Art/Environment/Terrain/Dirt B.terrainlayer` -> Soil_Anime_B
  Não altere tileSize, nem outros campos, nem o TerrainData, cena, Grass Anime/Dirt Anime.terrainlayer.

## Paleta (referência)
A grama 3D usa bottomTint ≈ (102,184,56) e topTint ≈ (204,237,92). A base do chão gramado deve casar com a base das
lâminas para não aparecer emenda: tons entre ~(88,160,52) e ~(150,200,72). Terra: ~(196,160,100) a ~(222,190,128),
sombra das manchas ~(170,132,84). Sem tons cinza na terra.

## Restrições
- Textura continua tileável (o assert de seam existente deve passar), 512 px / 8 m.
- Rode o script com o Python do sistema (numpy + Pillow) e confira que gerou os 8 PNGs.
- Não use Unity/MCP.

## Critério de aceitação
Script roda sem erro, 8 PNGs gerados, 2 .meta novos com GUID único (grep o GUID no repo para garantir), 4 terrainlayers
apontando para as texturas novas. Liste no final os GUIDs antigos e novos de cada layer.
