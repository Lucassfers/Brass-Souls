# tex-02 — UV em metros no gerador do vilarejo (para as texturas novas)

Leia antes `.boss/briefs/tex-00-contexto.md` (regras, tabela, pipeline). A tarefa tex-01 roda EM PARALELO e cria
`Fonte~/gerar_texturas_vila.py` e `Materiais/Vil_*.png`: não toque nesses arquivos e não dependa deles.

## Problema
As peças do gerador saem com a UV padrão das primitivas (ou sem UV útil). Com textura, isso estica/encolhe por peça. Precisamos de UV
em METROS (1 UV = 1 m; a escala de cada textura fica no material da Unity) em toda malha cujo material esteja na tabela do tex-00.

## Files
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (helpers antes de "# ===... MODELOS" e, se preciso, `gable_roof`).
- FBX regenerados (copiar SÓ depois das checagens): todos os `Assets/Art/Models/Vilarejo/SM_*.fbx` e `Assets/Art/Models/Vilarejo/Estrada/*.fbx`
  produzidos pelo gerador, mais `Estrada/SM_Caminho_Pedras.fbx` e `SM_Caminho_Pedras_Destruido.fbx` (rode `gerar_caminho.py`; veja no topo
  dele como ele recebe OUT e o caminho do gerador). Gere num OUT temporário `Assets/Art/Models/Vilarejo/Fonte~/_tex_build/` e apague-o no fim.
  NUNCA copie .meta, nunca substitua `Fonte~/Vilarejo_Steampunk.blend` nem `Marcos/`.
- Scripts/renders de checagem em `.boss/tex/` e `.boss/renders/tex02-*.png`.

## Regras da UV automática
1. Aplicar em TODA malha que vai para os FBX (CUR, VEG, partes móveis como roda/pás/velas), por FACE, quando o material da face está na
   tabela do tex-00 e a malha NÃO foi marcada como UV própria. Antes de aplicar modificadores (o bevel interpola a UV) — ex.: no começo
   de `finish_model`, depois de `bpy.context.view_layer.update()`.
2. Marcar como UV própria (não sobrescrever): toda malha que passa por `uv_box()` ou por blocos que escrevem UV à mão (cortina, bandô,
   folhas/flores/hera, floreira, tanque, roda...). Ex.: `me["uv_ok"] = 1` dentro de `uv_box` e nesses blocos. Confira cada
   `uv_layers.new` / `uv_box(` do arquivo e decida (as fitas de galho `Tronco` da hera podem manter a UV delas).
3. Projeção: eixo dominante da normal LOCAL da face; coordenadas LOCAIS multiplicadas pela escala do objeto (metros reais). Some um
   deslocamento por objeto em [0, 8) m nos dois eixos, sorteado por RNG LOCAL (`random.Random("<modelo>:<n>")`), para quebrar repetição.
4. Veio (materiais com "V" na tabela): V corre ao longo da MAIOR dimensão local da peça (bbox local x escala) sempre que esse eixo
   estiver no plano da face; nas faces de topo (normal ao longo do comprimento) tanto faz. Vale para vigas diagonais (eixos locais giram
   com a peça) e cilindros (eixo Z local).
5. Telhado: para faces com material Telhado e |normal_mundo.z| < 0.95: `up` = Z do mundo projetado no plano da face (normalizado),
   `right` = horizontal no plano; u = dot(p_mundo, right) / 1.8; v = (dot(p_mundo, up) - beiral) / (4 * h_fileira), V crescendo para
   a cumeeira. Nas águas de `gable_roof`, h_fileira = L / rows (o mesmo espaçamento das ripas de relevo já existentes) e `beiral` = ponto
   mais baixo da água, para que v = 0, 0.25, 0.5... caia exatamente nas ripas. Nos outros telhados (marquise da porta, moinho etc.) use
   h_fileira = 0.45 e beiral = vértice mais baixo da peça. Faces de Telhado quase horizontais: projeção normal em metros.
   Use matrix_world (com view_layer.update()) para a parte de mundo.

## Sorteio global intocado (obrigatório)
O gerador usa `random.seed(7)` global; qualquer chamada nova a `random.*` global muda todos os modelos seguintes. `finish_model` já loga
`RANDSTATE`. Rode o gerador do HEAD de agora (cópia em `.boss/tex/gerar_vilarejo_antes.py`, salve-a ANTES de editar) e o novo; todos os
RANDSTATE iguais.

## Geometria intocada (obrigatório)
Compare cada FBX novo com o atual de `Assets/` (import no Blender): por objeto, mesma contagem de vértices/faces, mesmo bbox (1e-4),
mesmos nomes de material nos slots e na mesma ordem. Só a UV pode mudar. Se algum modelo divergir (o gerador pode ter mudanças antigas
não exportadas), NÃO copie esse FBX e relate qual e o quê.

## Checagem visual
Gere uma textura de teste (`.boss/tex/uv_teste.png`: grade a cada 0.25 do tile, seta grande apontando +V, cores por quadrante) e
renderize em EEVEE, com ela em todos os materiais da tabela (escala 1 tile = 1 m; Telhado 1 tile = 1 UV), filtro Closest:
Casa_Grande 3/4 frente, Casa_Pequena_Destruida, Casa_Roda_Dagua (roda e bomba visíveis), Moinho_Vento, Estrada_Reta_Cobre, Poco.
Confira: setas das vigas ao longo da viga (inclusive diagonais), grade quadrada (sem esticar) em reboco/pedra, fileiras do telhado
alinhadas às ripas com seta para a cumeeira, nada de faixas esticadas nas laterais. Salve em `.boss/renders/tex02-*.png`.

## Relatório final (curto)
Arquivos; RANDSTATE (igual/diferente); tabela por FBX: copiado ou não + motivo; renders gerados; o que não fez.
