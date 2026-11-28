Autorização: a árvore de trabalho tem alterações locais de outras tarefas (outro Codex está mexendo em
Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py e Vil_*.png: NÃO toque neles). Não faça commit.

Goal: as texturas do mundo perderam o desenho grande da versão anterior (manchas da grama/terra, cor própria de cada pedra,
musgo nas juntas, pedrinhas e folhas do vaso). Repintar usando a versão antiga como ESBOÇO: cada pincelada pega a cor do esboço.

Files: ArtSource/Pincel/pincel.py (só ACRESCENTAR a função abaixo, sem mudar o resto), os 3 scripts do brief anterior
(generate_anime_textures.py, generate_environment_textures.py, gerar_texturas_vaso.py), os mesmos 16 PNG,
.boss/pincel/mundo_depois.png.

1. pincel.py, nova função (pura, compatível):
```python
def recolor(strokes, guide, tile_m, families, rng, weights=(0.25, 0.5, 0.25)) -> list[Stroke]:
    """guide = np.uint8 (H,W,3) do tile de referência. Para cada pincelada: amostra o guide no ponto médio (com wrap),
    acha a cor mais próxima entre todas as cores de todas as families (distância RGB), e devolve a pincelada com a cor
    = vizinha -1/0/+1 dentro DESSA family, sorteada com weights (limitado às bordas). Cor final em rgb."""
```
   + um caso no --selftest (guide metade preto/metade branco com families escura e clara: pinceladas do lado escuro
   ficam na family escura).
2. Em cada script: recupere o código ANTIGO de cada textura (git show HEAD:<arquivo>) como função `esboco_<nome>()`
   que devolve o albedo antigo em memória (não grava). O albedo novo = base chapada + scatter (receitas atuais) +
   recolor(guide=esboço). Families por textura, a partir das cores do esboço:
   - Grass_Anime/_B: 1 family verde (7 degraus, hue_step 5) cobrindo do verde escuro ao claro das manchas do esboço
     (as manchas grandes devem continuar visíveis, feitas de pinceladas).
   - Soil_Anime/_B: family marrom do chão + family clara das pedrinhas.
   - Stone_Wall/Stone_Floor: uma family para cada cor de pedra do esboço (cinza, creme, ...) + family de musgo +
     family de junta (lavender). Pinceladas continuam presas à laje (mask); pinceladas de musgo/junta ficam nas juntas.
   - Vaso_Terra: family de terra + pedrinhas (cinza/azul) + folhas (verde): pedrinhas e folhas do esboço continuam
     legíveis como grupinhos de 2-4 pinceladas curtas.
   - Vaso_Madeira: mantenha as frestas entre tábuas do esboço (linha lavender) e os nós.
   - Cortina_Tecido e Pedra_Tanque: já aprovadas, NÃO mude o resultado (mesmo PNG byte a byte).
   Pinceladas mais finas onde o esboço tem detalhe pequeno (pedrinha/folha): use uma segunda passada curta e fina só nos
   pixels em que o esboço difere muito da cor média local.
3. Normal maps: continuam vindo de Canvas.height(), como agora.

Done when: os 3 scripts rodam sem erro e imprimem as métricas de antes (média Y' ±5% da versão de HEAD, emenda <= 1.5×,
desvio Y' do terreno 6-12, pedra 10-18); --selftest do pincel passa; Cortina_Tecido.png e Pedra_Tanque.png idênticos ao
que estão agora (compare hash antes/depois); mundo_depois.png regenerado no mesmo layout de mundo_antes.png.
