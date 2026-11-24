Goal: Regerar 4 camadas da abertura ilustrada com a geração de imagens nativa do Codex (image_generation), substituindo os arquivos indicados.

Files (só estes; sobrescreva):
- Cinematics/Intro/illustrations/scene05/L1_bg.png
- Cinematics/Intro/illustrations/scene06/L1_bg.png
- Cinematics/Intro/illustrations/scene06/L2_hero.png
- Cinematics/Intro/illustrations/scene03/L2_souls.png
- Acrescente uma seção "Regeração 03b" no prompts.md de scene03, scene05 e scene06.

Rules:
- PROIBIDO usar qualquer imagem de Cinematics/ como referência nesta tarefa (a cidade grandiosa estava vazando para as cenas). Não abra nem passe a cidade da cena 1.
- Para L2_hero use SOMENTE docs/protagonista_modelo.png como referência (vista de costas, figura do meio). Nenhuma outra referência.
- L1 = opaco, paisagem. L2 = fundo TRANSPARENTE (RGBA). Não redimensione nem recorte.
- Até 2 tentativas por imagem. Confira cada resultado olhando a imagem: L1 das cenas 5 e 6 NÃO podem ter castelo, cidade grande, torres, cúpulas ou palácio. Se falhar, não salve arquivo falso; registre no prompts.md.
- Nada fora desses arquivos. Nenhum comando git que altere estado.

ESTILO BASE (início de todos os prompts):
"Hand-painted fantasy storybook illustration: elegant dark ink linework clearly outlining every shape, delicate transparent watercolor washes, parchment paper texture showing through, palette of turquoise, azure blue, sage green and warm golden highlights, glowing aether accents in bright blue #4D94FF to pale cyan, luminous and colorful, colored shadows (blue/green/violet, never black), balanced contrast. Avoid: photorealism, 3D render, low poly, gloomy or horror mood, brown or sepia monochrome, dominant orange lighting, Japanese motifs, anime screenshot, text, letters, numbers, watermark, signature, frame or border."
Camadas transparentes: acrescentar "On a fully transparent background, cut-out isolated element, clean edges, no background color, no ground shadow plate."

scene05/L1_bg: ESTILO BASE + "A remote, humble mountain valley at dusk, far from any city: soft periwinkle, lavender and turquoise evening sky with pink-gold cloud edges (not orange), rolling green hills, a silver river, tall blue mountains behind; on the far mountain slope a winding footpath with a long line of small blue lantern lights coming down toward the valley; the lower middle of the valley is open empty grassland. Pure nature only: NO castle, NO city, NO towers, NO domes, NO buildings at all."

scene06/L1_bg: ESTILO BASE + "Early morning dawn in a remote green valley: clear pale blue sky warming to soft gold and pink near the horizon (not orange), thin white mist between hills, a long dirt road winding away into the distance between hills toward far blue mountains in the north, a few trees and wildflowers; hopeful, bittersweet, luminous. Pure nature only: NO castle, NO city, NO towers, NO domes, NO buildings at all; the center foreground is open ground where a person could stand."

scene06/L2_hero: ESTILO BASE + "A young male hero seen from behind, full body, standing still and looking into the distance: spiky brown hair, dark brown leather armor with brass plates, buckles and straps, glowing cyan aether conduits along the arms and a glowing round aether core on the upper back, tattered maroon scarf and cape, brown boots with brass toe caps, holding a long sword with a glowing cyan blade lowered in his right hand. Exactly the same character and outfit as the reference image (back view), painted in ink and watercolor." + transparente.

scene03/L2_souls: ESTILO BASE + "About twelve small luminous human souls: simple soft pale cyan and white glowing wisps shaped like teardrop flames with long trailing tails, FACELESS (no eyes, no mouth), no objects attached, no gears, no lanterns; translucent and ethereal, scattered across the whole canvas at different sizes, all trailing upward as if being pulled downward." + transparente.

Done when (rode e cole a saída):
python -c "from PIL import Image;[print(p,Image.open(p).size,Image.open(p).mode,Image.open(p).convert('RGBA').getpixel((0,0))) for p in ['Cinematics/Intro/illustrations/scene05/L1_bg.png','Cinematics/Intro/illustrations/scene06/L1_bg.png','Cinematics/Intro/illustrations/scene06/L2_hero.png','Cinematics/Intro/illustrations/scene03/L2_souls.png']]"
e descreva em uma linha o que vê em cada imagem (confirmando: sem cidade nas cenas 5 e 6; herói de costas fiel à referência; almas sem rosto).
