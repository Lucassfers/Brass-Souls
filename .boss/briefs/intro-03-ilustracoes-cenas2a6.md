Goal: Gerar com a sua ferramenta nativa de geração de imagens (image_generation) as camadas das cenas 2 a 6 da abertura ilustrada e salvá-las como PNG nos caminhos exatos abaixo.

Files (só estes; crie as pastas):
- Cinematics/Intro/illustrations/scene02/{L1_bg.png, L2_airship.png, L3_gear.png, prompts.md}
- Cinematics/Intro/illustrations/scene03/{L1_bg.png, L2_souls.png, L3_pipes.png, prompts.md}
- Cinematics/Intro/illustrations/scene04/{L1_bg.png, L2_master.png, L3_chains.png, prompts.md}
- Cinematics/Intro/illustrations/scene05/{L1_bg.png, L2_village.png, L3_foreground.png, prompts.md}
- Cinematics/Intro/illustrations/scene06/{L1_bg.png, L2_hero.png, L3_foreground.png, prompts.md}

Rules:
- Use SOMENTE a geração de imagens embutida do Codex. Nada de instalar, APIs externas, download ou desenho por código.
- L1_bg = imagem OPACA, paisagem, o maior tamanho paisagem disponível (ex.: 1536x1024). L2/L3 = fundo TRANSPARENTE (RGBA), elementos recortados.
- Não redimensione nem recorte. Se a ferramenta salvar em outro lugar, copie o PNG original para o caminho pedido.
- Referências oficiais (abra/visualize antes; se a ferramenta aceitar imagem de referência, passe-a): docs/boss_final_goblin.png (para L2_master) e docs/protagonista_modelo.png (vista de costas, para L2_hero). Veja também Cinematics/Intro/illustrations/scene01/L2_city.png para manter o MESMO estilo de traço e aquarela em todas as cenas.
- Gere cada imagem no máximo 2 vezes; escolha a melhor. Se falhar, NÃO crie arquivo falso; registre em prompts.md.
- Em cada prompts.md: prompt exato, tamanho, observações.
- Não mexa em nada fora dessas pastas. Nenhum comando git que altere estado.

ESTILO BASE (início de TODOS os prompts):
"Hand-painted fantasy storybook illustration, same style as a single illustrated book: elegant dark ink linework clearly outlining every shape, delicate transparent watercolor washes, parchment paper texture showing through, subtle steampunk machinery, brass gears and copper accents, palette of turquoise, azure blue, sage green and warm golden highlights, glowing aether accents in bright blue #4D94FF to pale cyan, luminous and colorful, colored shadows (blue/green/violet, never black), balanced contrast. Avoid: photorealism, 3D render, low poly, gloomy or horror mood, brown or sepia monochrome, dominant orange lighting, Japanese motifs, anime screenshot, text, letters, numbers, watermark, signature, frame or border."
Para camadas transparentes acrescente no fim: "On a fully transparent background, cut-out isolated element, clean edges, no background color, no ground shadow plate."

CENA 2 — o florescer (cidade viva)
L1_bg: "Street-level view inside a bright steampunk fantasy city: a lively plaza with cobblestones, colorful market awnings in teal and sage, brass street lamps with blue aether glass, tall elegant buildings with copper domes and clock faces, small steam carts, many tiny townsfolk in colorful clothes walking, blue sky with white clouds above; the upper third of the image is open sky (room for an airship to fly through)."
L2_airship: "A single elegant steampunk airship seen from the side, cream canvas balloon with brass ribs, wooden gondola with copper propellers and small blue aether lanterns, little white steam puffs, flying to the right."
L3_gear: "A single large ornate brass gear wheel seen perfectly front-on, centered, round, intricate spokes, copper hub with a glowing blue aether crystal in the center, ink outlined."

CENA 3 — o preço (o Éter Negro devora almas)
L1_bg: "A vast underground cavern beneath the city, lit by eerie but colorful light: huge brass pipes and copper tanks descending into the rock; deep in the center a crack in the stone seeping Black Aether — swirling dark indigo smoke laced with electric blue #4D94FF glowing veins; dominant teal, indigo and violet tones with bright cyan highlights, readable and luminous, not black; an aura of danger and wonder."
L2_souls: "A scattered group of about twelve small luminous souls: soft pale cyan and white wisps shaped like teardrop flames with faint gentle faces, glowing, spread across the whole canvas, all drifting downward toward the bottom center."
L3_pipes: "Foreground framing on the left and right edges only: thick brass pipes with rivets, valves and pressure gauges, a few drops of dark indigo Black Aether with blue glow dripping from a pipe joint; the center of the canvas completely empty."

CENA 4 — o Mestre (quem domina o Éter Negro)
L1_bg: "Twilight over a rugged goblin war camp on a rocky ridge: deep violet and blue sky with first stars, crooked tents and scrap-metal towers, many blue Black Aether lanterns hanging on poles, tiny pairs of glowing blue goblin eyes between the tents, distant mountains in cool blue mist; colorful night palette (violet, indigo, teal, blue glow), not black."
L2_master: "The goblin Master, full body, front view, standing tall and menacing: a green-skinned goblin with pointed ears and glowing blue eyes inside a massive bulky steampunk brass-and-iron armored suit, skull-shaped helmet with spikes, three smoking chimney stacks on the back with blue glowing windows, huge cannon-like right arm with blue glow, heavy left fist, round chest plate with a glowing blue aether sun symbol, spiral rune engravings on shoulders and knees, tattered brown loincloth banner; he holds glowing blue chains in his left fist. Same design as the reference image, painted in the storybook ink-and-watercolor style."
L3_chains: "Foreground: several heavy dark iron chains crossing the lower corners and edges diagonally, wrapped in wisps of dark indigo Black Aether smoke with electric blue glow; the center of the canvas completely empty."

CENA 5 — Pedraluz (a vila que dormia)
L1_bg: "A peaceful green mountain valley at dusk: soft periwinkle, lavender and turquoise evening sky with pink-gold edges on the clouds (not orange), rolling green hills, a silver river, tall blue mountains behind; on the mountain slope a winding path with a long line of small blue lantern lights coming down toward the valley; the lower middle of the valley is open grassland (room for a village)."
L2_village: "A small humble village: a cluster of cozy stone-and-timber cottages with slate roofs, a little stone well, a small wooden water wheel and one modest brass windmill, warm yellow lit windows, flower boxes, a dirt road leading out; compact group centered horizontally in the lower half."
L3_foreground: "Foreground framing at the bottom: tall wild grass, lavender and white wildflowers and a wooden fence post along the bottom edge and lower corners; everything above the lower third is empty."

CENA 6 — o sobrevivente (amanhecer)
L1_bg: "Early morning dawn after a long night: a clear pale blue sky warming to soft gold and pink near the horizon (not orange), thin white mist in a green valley, a small quiet village in the middle distance with thin white smoke rising from a few roofs, a long dirt road winding away to the north between hills toward distant blue mountains; hopeful, bittersweet, luminous."
L2_hero: "A young male hero seen from behind, standing still and looking into the distance: spiky brown hair, dark brown leather armor with brass plates, buckles and straps, glowing cyan aether conduits on the arms and a glowing round aether core on the upper back, tattered maroon scarf and cape fluttering, brown boots with brass toe caps, holding a long sword with a glowing cyan blade lowered in his right hand. Full body, back view. Same character as the reference image, painted in the storybook ink-and-watercolor style."
L3_foreground: "Foreground framing at the bottom: grass tufts with dew, small white and blue flowers along the bottom edge and corners; everything above the lower quarter is empty."

Done when (rode e cole a saída):
python -c "from PIL import Image;import glob;[print(p,Image.open(p).size,Image.open(p).mode,Image.open(p).convert('RGBA').getpixel((0,0))) for p in sorted(glob.glob('Cinematics/Intro/illustrations/scene0[2-6]/*.png'))]"
L1 = opaco; L2/L3 = RGBA com alpha 0 no canto (0,0).
