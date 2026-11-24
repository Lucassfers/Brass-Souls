Goal: Gerar com a sua ferramenta nativa de geração de imagens (image_generation) as 4 camadas da cena 1 de uma abertura ilustrada e salvá-las como PNG nos caminhos exatos abaixo.

Files (só estes; crie as pastas):
- Cinematics/Intro/illustrations/scene01/L0_paper.png
- Cinematics/Intro/illustrations/scene01/L1_sky.png
- Cinematics/Intro/illustrations/scene01/L2_city.png        (fundo TRANSPARENTE)
- Cinematics/Intro/illustrations/scene01/L3_foreground.png  (fundo TRANSPARENTE)
- Cinematics/Intro/illustrations/scene01/prompts.md (os prompts exatos usados + tamanho pedido + ferramenta)

Rules:
- Use SOMENTE a geração de imagens embutida do Codex. Não instale nada, não use APIs externas, não baixe imagens da internet, não desenhe com código.
- Formato paisagem, o maior tamanho paisagem que a ferramenta oferecer (ex.: 1536x1024). Não redimensione nem recorte.
- Se a ferramenta salvar em outro lugar, copie o PNG original para o caminho pedido.
- Não mexa em nada fora de Cinematics/Intro/illustrations/scene01/.
- Se a geração falhar, NÃO crie arquivo falso; escreva o erro em prompts.md e pare.

ESTILO BASE (inclua no início de TODOS os prompts, exceto L0):
"Hand-painted fantasy storybook illustration, elegant dark ink linework clearly outlining every shape, delicate transparent watercolor washes, parchment paper texture showing through, whimsical fantasy architecture, subtle steampunk machinery, brass gears and copper accents, palette of turquoise, azure blue, sage green and warm golden highlights, glowing aether accents in bright blue #4D94FF to pale cyan, bright luminous daylight, colored shadows (blue/green, never black), balanced contrast. Avoid: photorealism, 3D render, dark or gloomy mood, horror, brown or sepia monochrome, dominant orange lighting, Japanese motifs, anime screenshot, text, letters, watermark, signature, frame or border."

PROMPTS:
L0_paper — "Blank sheet of warm ivory handmade watercolor paper, subtle fibers and cold-press grain, very faint pale stains at the edges, evenly lit, flat top-down scan, no drawing, no text, no objects."
L1_sky — ESTILO BASE + "Wide open sky only, no buildings, no ground: deep azure gradient sky with big soft white and cream cumulus clouds painted in wet watercolor, a few faint pale-blue silhouettes of enormous floating brass gears far away among the clouds, airy and bright, the lower third fades into pale mist."
L2_city — ESTILO BASE + "On a fully transparent background: a magnificent steampunk fantasy city of the Order of Arcane Steam seen from afar, standing on a rocky plateau with green terraces and waterfalls: slender towers with brass domes and copper spires, arched stone bridges, huge visible clockwork gears built into the walls, chimneys releasing white steam, glass conduits glowing aether-blue, little banners. The city sits in the lower two thirds of the canvas, centered, with empty transparent area above it (no sky painted). Cut-out isolated element, clean edges, no background color."
L3_foreground — ESTILO BASE + "On a fully transparent background: foreground framing elements only, along the left and right edges and the bottom corners: leafy tree branches with sage and emerald green leaves and tiny white flowers on the left, an ornate brass pipe with a pressure valve and a few copper gears on the right, tall grass tufts at the bottom corners. The whole center of the canvas is empty and transparent. Cut-out isolated elements, no background color."

Done when (rode e cole a saída no fim):
python -c "from PIL import Image;import glob;[print(p,Image.open(p).size,Image.open(p).mode) for p in sorted(glob.glob('Cinematics/Intro/illustrations/scene01/*.png'))]"
L2 e L3 têm de sair com modo RGBA e canto (0,0) com alpha 0: python -c "from PIL import Image;[print(n,Image.open(f'Cinematics/Intro/illustrations/scene01/{n}.png').convert('RGBA').getpixel((0,0))) for n in ('L2_city','L3_foreground')]"
