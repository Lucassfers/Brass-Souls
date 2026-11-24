Goal: Na cena 4 da abertura, trocar o goblin Mestre por uma SILHUETA misteriosa de algo enorme, sem refazer as outras cenas.

Files (só estes):
- Cinematics/Intro/illustrations/scene04/L2_silhouette.png (novo; NÃO apague nem altere L2_master.png)
- Cinematics/Intro/illustrations/scene04/prompts.md (acrescentar seção "Silhueta")
- Cinematics/Intro/blender/scene04.py (trocar a camada L2 para a silhueta e ajustar enquadramento)
- Quadros de checagem em Cinematics/Intro/renders/checks/ (scene04_a/b/c.png, sobrescrever)
Nenhum comando git que altere estado. Blender: "D:\Steam\steamapps\common\Blender\blender.exe" -b. FFmpeg não está acessível no seu sandbox.

1) Gerar a imagem com a sua geração de imagens nativa (image_generation), paisagem, fundo TRANSPARENTE (RGBA), sem usar nenhuma imagem como referência. Até 2 tentativas; escolha a melhor e confira olhando.
Prompt:
"Hand-painted fantasy storybook illustration, ink and watercolor on paper. A colossal, looming silhouette of an unknown giant figure, seen from the front from the waist up, filling most of the canvas height: broad massive shoulders, head slightly lowered, its whole body a nearly solid mass of deep indigo and violet ink wash with subtle watercolor variation inside, edges dissolving into swirling dark smoke and ink bleeds at the bottom and sides. No visible details: no face, no armor, no ears, no horns, no recognizable species. Only two small piercing glowing blue (#4D94FF) eyes high in the head, and faint glowing blue chains hanging from where its hands would be. Mysterious and ominous, but painted in a luminous storybook style, colored shadows, never pure black. On a fully transparent background, cut-out isolated element, clean edges, no background color. Avoid: text, letters, watermark, frame, photorealism, 3D render."
Rejeite se aparecer rosto, orelhas pontudas, capacete, armadura ou se parecer um goblin.

2) scene04.py: a camada que hoje usa L2_master.png passa a usar L2_silhouette.png. Mantenha os tempos atuais (revelação radial do centro, ink 0.2–2.2, color 1.6–3.8, L1_bg depois, out 8.0–9.0). Enquadramento: a silhueta maior que o Mestre — topo da cabeça ~6% abaixo da borda superior, base saindo pela borda inferior (fumaça de baixo cortada pelo quadro), centralizada; centro radial da revelação perto dos olhos. "ether" pulse forte só nos azuis (olhos e correntes). bob de respiração lento (0.004 da altura, período 5 s). Se a borda de fumaça trouxer halo claro, use o remapeamento de alpha por camada (como na cena 1).

3) Renderize a 100% os quadros de checagem scene04_a (~1.2 s), scene04_b (~5.0 s), scene04_c (~7.7 s) e descreva cada um em uma linha. Esperado: em (a) uma mancha de nanquim se espalhando e tomando forma sobre o papel; em (b) silhueta enorme sobre o acampamento violeta, só olhos e correntes brilhando; (c) aproximação sem cortar os olhos.

Done when: L2_silhouette.png existe (RGBA, alpha 0 no canto 0,0), scene04.py aponta para ela, 3 checagens renderizadas e descritas.
