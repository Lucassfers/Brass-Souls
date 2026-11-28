Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Trabalhe sobre elas sem mexer nelas; crie/altere SOMENTE os arquivos listados em Files. Não faça commit.

Goal: criar um motor de pincel em Python que pinta texturas de jogo "pincelada por pincelada", em que cada pincelada é uma lista de números e o motor a pinta como um pincel chato real.

Files (criar):
- ArtSource/Pincel/pincel.py
- .boss/pincel/demo.png (saída do --demo)

Contexto: as texturas do jogo são tiles seamless, 128-512 px, filtro Point na Unity (visual pixelado), escala em metros
(ex.: reboco = 512 px cobrindo 3 m). Veja o estilo de código de Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py
(numpy + Pillow, sementes determinísticas por nome). Python 3 do sistema, SÓ numpy e Pillow (nada de instalar pacote).

Interface (exata):
```python
Stroke = tuple  # (x_m, y_m, angle_deg, length_m, width_m, rgb)  x,y = ONDE COMEÇA, em metros dentro do tile;
                # angle 0 = para a direita, positivo = sobe para a direita (anti-horário para quem olha); rgb = (r,g,b) 0-255

def family(base_rgb, steps=7, value_step=0.045, hue_step=3.0, sat_step=0.0) -> list[tuple]:
    """Família de cor: índice steps//2 == base. Cada degrau para baixo escurece value_step (HSV V) e gira o matiz
    hue_step graus em direção ao azul/lavanda (sombra fria); cada degrau para cima clareia e gira para o quente.
    Nunca muda mais que 1 degrau de cada vez entre índices vizinhos."""

def lavender(rgb, amount=0.2) -> tuple:  # mistura leve com lavanda (#9C8FC4) e escurece um pouco: tom de fresta/junta

class Canvas:
    def __init__(self, size_px, tile_m, base_rgb, supersample=2, seed='...'): ...  # começa com UMA cor chapada (base)
    def stroke(self, s: Stroke, mask=None): ...   # mask: np.bool_ (size_px, size_px) opcional; pinta só onde True
    def paint(self, strokes, mask=None): ...      # pinta a lista em ordem
    def image(self) -> PIL.Image                  # RGB, size_px x size_px
    def height(self) -> np.ndarray                # float32 0..1, espessura acumulada de tinta (para normal map)

def scatter(rng, tile_m, palette, base_index, coverage, angle, angle_jitter, length, width,
            cross_frac=0.08, cross_length=None, region=None) -> list[Stroke]:
    """Gera pinceladas seguindo as regras: posições uniformes no tile (ou só dentro de region = bbox em metros
    (x0,y0,x1,y1)), quantidade = coverage * área / área média da pincelada; ângulo = angle ± angle_jitter;
    length/width = (min,max) em metros; cor = palette[base_index + d], d sorteado em (-2,-1,-1,0,0,1,1,2) e limitado à paleta;
    cross_frac das pinceladas são curtas (cross_length ou 0.4*length) e atravessadas (angle-90 ± 15)."""
```

Como o pincel deve pintar (o que importa visualmente):
1. Desenhe em supersample (size*ss) e reduza no fim com Image.BOX (ss=1: sem redução).
2. Corpo sólido: polígono do início ao fim, largura w, SEM alpha e SEM degradê (cor chapada). Pontas suaves por forma,
   não por transparência: o corpo afina nos primeiros/últimos ~15% do comprimento.
3. Cerdas: ~1 fio por 1.5 px finais de largura, cada fio com 1 px final de espessura, distribuídos na largura com jitter.
   Cada fio começa e termina em ponto aleatório (início em 0-20% de L, fim em 65-100% de L, ~25% passam um pouco
   da ponta = rabo de pincel seco), cor = cor da pincelada meio degrau mais clara ou mais escura (alternando ao acaso),
   ~30% dos fios têm uma falha (pincel seco).
4. Seamless: pinceladas que cruzam a borda são desenhadas também nos deslocamentos ±tile (wrap toroidal).
5. Pincelada com mask: rasterize só no bbox da pincelada e aplique a máscara nesse recorte (desempenho).
6. height(): +1 no corpo, +0.5 nos fios, normalizado 0..1.
Desempenho: 512 px, ss=2, 3000 pinceladas em menos de 20 s.

CLI: `python ArtSource/Pincel/pincel.py --demo .boss/pincel/demo.png` gera uma folha com:
(a) tile de reboco 512 px / 3 m, base #E3D6B9, family padrão, scatter coverage 1.8, angle 38, jitter 5,
    length (0.25,0.6), width (0.07,0.16), renderizado com ss=1 E com ss=2 lado a lado, cada um rotulado;
(b) o tile ss=2 repetido 2x2 (para conferir emenda);
(c) UMA pincelada grande (largura 0.4 m) ampliada 3x com NEAREST, para conferir as cerdas;
(d) a paleta da family como amostras rotuladas com o índice.
E imprime: nº de pinceladas, tempo de cada render, desvio padrão de Y' (0.2126R+0.7152G+0.0722B, 0-255) de cada tile.

Done when (rode e mostre a saída):
- `python ArtSource/Pincel/pincel.py --demo .boss/pincel/demo.png` termina sem erro e grava o PNG.
- `python ArtSource/Pincel/pincel.py --selftest` passa asserts: emenda (diferença média borda esquerda×direita e topo×base
  <= 1.5 × a diferença média entre colunas/linhas vizinhas do interior); image() RGB no tamanho certo; uma pincelada com
  mask não pinta fora da máscara; uma pincelada que cruza a borda direita aparece na borda esquerda; family com índices
  vizinhos diferindo no máximo value_step+0.01 em V; mesma seed = mesmo PNG (determinismo).
Não altere nada fora de Files. Não use Unity.
