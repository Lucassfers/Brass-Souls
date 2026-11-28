Autorização: a árvore de trabalho tem alterações locais de outras tarefas. Não mexa nelas. Não faça commit.

Goal: o vilarejo repintado perdeu o desenho aprovado (veio e nós da madeira, tijolos aparecendo no reboco, escorridas do
RebocoSujo, cores de cada pedra, pedrinhas da terra), a madeira ficou com o veio na direção errada e os metais parecem
madeira. Repintar usando a versão antiga como ESBOÇO (underpainting), como já foi feito no mundo.

Files:
- Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila_esboco.py (criar: cópia de `git show HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py`,
  sem main/CLI e sem gravar nada; expõe esboco(name) -> PIL.Image RGB = albedo antigo ANTES do calibrate e do CONTRAST)
- Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py
- ArtSource/Pincel/pincel.py: SÓ corrigir o overflow com rgb np.uint8 (converta para int na entrada de Canvas/stroke/
  family/lavender) e acrescentar caso no --selftest; não mude mais nada
- Vil_*.png (os mesmos 28) e .boss/tex/*

Como pintar: veja como generate_anime_textures.py e gerar_texturas_vaso.py usam recolor(strokes, guide, tile_m, families, rng)
do pincel.py. Albedo = base chapada + pinceladas das receitas + recolor(guide = esboço). Families de cada material a
partir das cores do esboço (uma family por cor importante: ex. Reboco = reboco + tijolo + argamassa; RebocoSujo = reboco
+ sujeira + tijolo; Pedra = uma por tom de pedra + junta lavender; Porta = verde-azulado + lascas; Terra = chão + pedrinhas).
Variantes B/C: o esboço da variante é o esboço da A com o mesmo deslocamento de matiz/saturação/valor da variante.

Correções obrigatórias:
1. Madeira, MadeiraClara, MadeiraQueimada, Tronco, Porta, PortaEscura: veio ao longo de V (angle 90 no tile, vertical
   na imagem), igual ao esboço. Máscaras de tábua/estrutura têm de coincidir com as do esboço (tábuas verticais).
   Linhas de veio e nós do esboço continuam legíveis: segunda passada de pinceladas finas (width 0.008-0.015 m) só onde o
   esboço tem linha de veio/nó (pixels em que o esboço difere muito da cor média local), seguindo a direção do veio.
2. Tijolos aparentes do Reboco/RebocoSujo e escorridas do RebocoSujo: continuam legíveis como no esboço, feitos de
   pinceladas pequenas (tijolo: pinceladas horizontais curtas por tijolo; escorrida: pinceladas verticais finas).
3. Latao, Cobre, Ferro: metal, não madeira. Pinceladas longas e largas (length 0.15-0.35, width 0.03-0.06 no tile de
   0.5 m), value_step 0.02, faixa de brilho do esboço preservada, manchas de pátina do esboço preservadas.
   Faixa de desvio Y' dos metais passa a 6-12.
4. Pedra/PedraEscura: cada pedra fica com a cor dela no esboço (creme, cinza...), não todas iguais.
5. Não pioram: Folha, Folha2, Musgo, Lona e Telhado (A/B/C) já foram aprovados; podem continuar como estão agora
   (mesmo PNG) se o esboço não acrescentar nada.

Done when: `python "Assets/Art/Models/Vilarejo/Fonte~/gerar_texturas_vila.py"` gera os 28 PNG com todas as validações
passando (média ±5%, piso 15%, emenda, faixas de desvio); `python ArtSource/Pincel/pincel.py --selftest` passa;
gere .boss/pincel/vila_ab.png: para cada material, esboço (HEAD) ao lado do novo, 200 px cada, com o nome.
