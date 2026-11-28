Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: levar a pintura pincelada por pincelada (motor ArtSource/Pincel/pincel.py) para as texturas do resto do mundo:
terreno anime, Stone Ruin e as texturas de vaso/tanque/cortina do vilarejo.

Files (alterar SÓ estes):
- Assets/Art/Environment/Textures/generate_anime_textures.py  -> Grass_Anime, Grass_Anime_B, Soil_Anime, Soil_Anime_B (Albedo + Normal)
- Assets/Art/Environment/Textures/generate_environment_textures.py -> SÓ Stone_Wall e Stone_Floor (Albedo + Normal); não regere os outros
- Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vaso.py -> Vaso_Madeira, Vaso_Terra, Cortina_Tecido, Pedra_Tanque
- os PNG de saída desses nomes (já existem; mantenha nomes, resolução, metros por tile e caminhos)
- .boss/pincel/mundo_antes.png e .boss/pincel/mundo_depois.png (folha comparativa)
NÃO crie .meta, NÃO mexa em .mat, .terrainlayer, cenas, shaders nem no pincel.py (bug nele: reporte).

Contexto: leia ArtSource/Pincel/pincel.py (family, lavender, Canvas, scatter, Canvas.height) e veja como
Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py já usa o motor (importe igual: sys.path ROOT/'ArtSource'/'Pincel').
Antes de alterar, gere mundo_antes.png com os PNG atuais (lado a lado, cada um com o nome) para comparar depois.

Regras gerais: o que é ruído/faceta/mancha vira pinceladas; a estrutura (lajes de pedra, juntas) continua vindo do código atual.
Uma family por textura a partir da paleta/cor média atual de cada uma (a cor média final deve ficar a ±5% de Y' da atual,
para o terreno não mudar de tom na cena). Juntas/frestas = lavender. Normal map: derive de Canvas.height() (espessura da
tinta) com a mesma função de normal que o script já usa e força parecida com a atual. Seamless obrigatório.

Receitas:
- Terreno (tiles de 8-16 m, usados com shader anti-tile; a grama de runtime cobre o perto, a textura aparece de longe):
  pinceladas pequenas e densas, nenhuma mancha grande que marque a repetição.
  Grass_Anime/_B: angle sorteado 60-120 (quase vertical), length (0.12,0.35), width (0.04,0.09), cov 2.0;
  family com hue_step 5 (escuro verde-azulado, claro verde-amarelado). _B com semente própria.
  Soil_Anime/_B: angle 10, jitter 20, length (0.1,0.3), width (0.04,0.1), cov 2.2, + pedrinhas curtas índice +2.
  Desvio de Y' (0-255) entre 6 e 12 (o atual serve de referência; não passe de 12: terreno com contraste alto vira camuflagem).
- Stone_Wall / Stone_Floor: por laje (mask), ângulo próprio por laje, length (0.08,0.25), width (0.03,0.07), cov 2.0;
  terço de cima de cada laje com índices +1/+2; juntas lavender. Desvio de Y' 10-18.
- Vaso_Madeira: igual à madeira do vilarejo (tábuas, angle 0, fios finos). Vaso_Terra: como Soil, em escala de vaso.
  Cortina_Tecido: duas passadas cruzadas finas (angle 0 e 90), value_step 0.025. Pedra_Tanque: como Stone_Wall.
  Mantenha a semântica atual de cada uma (veja o que o script faz hoje).

Done when (rode e mostre o fim da saída):
- `python Assets/Art/Environment/Textures/generate_anime_textures.py`, o generate_environment_textures.py só para as duas
  pedras (adicione argumento de nomes se precisar) e `python "Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vaso.py"`
  rodam sem erro; imprima para cada PNG: tamanho, média Y' antes→depois, desvio Y', emenda borda/interior.
- Média Y' de cada textura a ±5% da anterior; emenda <= 1.5 × interior; desvio nas faixas acima.
- mundo_depois.png gerado, no mesmo layout de mundo_antes.png.
- `git status --short` mostra só os 3 scripts, os PNG desses nomes e .boss/.
