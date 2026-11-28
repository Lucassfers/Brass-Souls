Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: repintar as 20 texturas do vilarejo com o motor de pincel (pincelada por pincelada, estilo denso) e criar
variantes B/C de Reboco, RebocoSujo, Madeira e Telhado.

Files (alterar/criar SÓ estes):
- Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py (alterar)
- Assets/Art/Models/Vilarejo/Materiais/Vil_*.png (regerar os 20; criar Vil_Reboco_B/C, Vil_RebocoSujo_B/C, Vil_Madeira_B/C, Vil_Telhado_B/C)
- .boss/tex/* (folhas de revisão que o script já gera)
NÃO crie .meta, NÃO mexa em .mat, FBX, cenas, nem em ArtSource/Pincel/pincel.py (se achar bug nele, reporte).

Contexto: leia ArtSource/Pincel/pincel.py (API: family, lavender, Canvas, scatter; Stroke = (x_m, y_m, angle_deg,
length_m, width_m, rgb), x,y = onde começa). Importe-o com sys.path.insert(0, str(ROOT/'ArtSource'/'Pincel')).
Use Canvas(..., supersample=SS) com SS definido no topo do pincel.py demo aprovado (se não houver constante, use 2).
UV das malhas: em METROS por face, veio/fileira ao longo de U (maior dimensão); telhado com fileiras alinhadas às ripas.
Por isso direções abaixo são no espaço do tile: 0° = ao longo de U.

O que manter: CLI (nomes opcionais), SPECS (res, metros, cor), sementes por nome, calibrate() da média, validate(), sheets(),
caminhos de saída, docstring atualizada. A ESTRUTURA de cada material (layout das tábuas, pedras voronoi, fileiras do telhado,
frestas) continua vindo das funções atuais; o que muda é o PREENCHIMENTO: tudo que hoje é cloud/blob/flake/specks/
manchas vira pinceladas. Apague as funções de ruído que ficarem sem uso. Sem ruído por pixel, sem blur, sem degradê.

Regras de cor (valem para todos): uma family por material a partir da cor do SPECS; pinceladas com índice base ±1/±2
(scatter já faz); frestas/juntas/vãos = lavender(tom 2-3 degraus abaixo, amount 0.15-0.25), nunca preto/marrom.
Sem laranja dominante; não deixe nenhum material mais saturado que hoje.

Receitas (metros; "cov" = coverage do scatter):
- Reboco / RebocoSujo: base chapada; scatter cov 1.8, angle 38, jitter 5, length (0.25,0.6), width (0.07,0.16),
  cross_frac 0.08. RebocoSujo: + segunda passada cov 0.35 só com índices -2/-3 em aglomerados (escolha 5-8 centros e
  espalhe pinceladas em raio 0.4 m em volta), todas no mesmo ângulo 38: lê como reboco gasto, não como mancha.
- Madeira, MadeiraClara, Porta, PortaEscura: por tábua (mask da tábua), base da tábua = family[base ± 1 sorteado],
  scatter angle 0, jitter 2, length (0.3,0.9), width (0.015,0.04), cov 2.2, cross_frac 0. Nós: 0-2 por tile,
  8-12 pinceladas curtas (0.03-0.06 m) tangentes a um círculo de raio 0.03-0.05 m, índice -2. Frestas = lavender.
- Tronco: igual madeira, width (0.02,0.05), + pinceladas de fenda índice -3 width 0.01-0.02 cov 0.3.
- MadeiraQueimada: madeira com family escurecida, + pinceladas de cinza (índice +2/+3) cov 0.25. Sem brasa laranja.
- Pedra, PedraEscura: por pedra (mask da pedra) ângulo próprio sorteado 0-180, scatter cov 2.0, length (0.06,0.2),
  width (0.02,0.05); + pinceladas índice +1/+2 no terço de cima de cada pedra (luz de cima) cov 0.6; juntas lavender.
- Telhado: por telha/fileira (mask), angle 90 (ao longo de V), jitter 4, length (0.1,0.3), width (0.02,0.05), cov 2.0;
  borda de baixo de cada fileira com faixa de pinceladas horizontais índice -2 lavender amount 0.15.
- Rejunte, Terra: scatter angle 10, jitter 15, length (0.06,0.2), width (0.025,0.06), cov 2.2; Terra + pedrinhas:
  20-40 pinceladas curtas (0.02-0.04 m) índice +2.
- Musgo, Folha, Folha2: angle sorteado por pincelada 30-150, length (0.04,0.12), width (0.02,0.04), cov 2.4;
  family com hue_step maior (5°): escuro vai para verde-azulado, claro para verde-amarelado.
- Lona: duas passadas cruzadas (angle 0 e 90, jitter 2), length (0.2,0.5), width (0.01,0.02), cov 1.2 cada, value_step 0.025.
- Latao, Cobre, Ferro (128 px / 0.5 m): angle 0, jitter 3, length (0.05,0.15), width (0.01,0.025), cov 2.0;
  + reflexos índice +2/+3 cov 0.15 e sombras índice -2 cov 0.15.

Contraste: remova o dict CONTRAST (multiplicador) e ajuste value_step da family de cada material para o desvio padrão de
Y' (0-255) cair na faixa: Reboco/RebocoSujo 7-12; Madeira*/Porta*/Tronco 9-16; Pedra* 10-18; Telhado 9-16;
Rejunte/Terra 8-14; Musgo/Folha* 8-14; Lona 5-9; metais 10-18. Acrescente em validate() a coluna desvio_Y e um assert da faixa.

Variantes (mesmo res/tile/receita, semente própria 'nome_B'/'nome_C', saída Vil_<Nome>_B.png / _C.png, entram no CLI e
nas folhas): Reboco/RebocoSujo/Madeira: B = mais rosada (matiz -4°, saturação +4%), C = mais cremosa (saturação -5%,
valor +3%). Telhado: B = matiz +10° (para verde-azulado), C = matiz -12° (para ardósia lavanda). Luminância média igual
à da A (±3%). A cor alvo do validate() de cada variante é a sua própria base deslocada.

Done when (rode e mostre o fim da saída):
- `python "Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py"` gera os 28 PNG, todas as validações passam
  (média ±5%, nada abaixo de 15% Y', emenda, faixa de desvio) e imprime a tabela; tempo total < 4 min.
- As folhas de revisão em .boss/tex foram regeradas e incluem as variantes.
- `git status --short` mostra só gerar_texturas_vila.py, Vil_*.png (20 modificados + 8 novos) e .boss/.
