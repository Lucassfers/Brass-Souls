# det-01 — janelas, porta, lampião, cantoneiras e calhas das casas

Leia antes `.boss/briefs/det-00-contexto.md` (regras, sorteio global, hera).

## Files
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`: `window()`, `door_at()` (só o ramo NÃO-ruína), `lantern_wall()`, `house()`,
  linhas novas de `mat(...)`, log RANDSTATE em `finish_model`, chamada do moinho (kwargs abaixo).
- Copiar: os 6 FBX das casas (`SM_Casa_Pequena`, `SM_Casa_Grande`, `SM_Casa_Roda_Dagua` e `_Destruida`) e `SM_Moinho_Vento.fbx`
  (o moinho usa `window()`/`door_at()`). `.meta` não mudam.
- Scripts/renders auxiliares em `.boss/det/`.

## 1. Janelas (`window`)
Mantenha moldura, vidro, arco, peitoril e o ramo RUIN nas mesmas posições. Troque/acrescente:
- **Caixilhos em grade**: barra vertical central (0.045 larg.) da base ao topo do arco; 2 barras horizontais em z - h/6 e z + h/6
  (2 colunas x 3 linhas de vidros); no arco, 2 raios de z+h/2 a ±45° até a borda do vidro. Madeira, e = 0.08 como hoje.
- **Arco de pedra** (só `arched`): 7 aduelas em volta da moldura do arco, raio w/2 + 0.20, alternando Pedra/PedraEscura, bevel 0.015,
  chave central maior (como as da porta, em escala menor). Janela sem arco: verga de pedra (w+0.30, 0.14, 0.12) logo acima.
- **Peitoril**: mantenha e acrescente 2 mísulas de pedra (0.10 x 0.14 x 0.12) sob as pontas.
- **Cortinas** (não em RUIN): em cada lado do vidro, painel de tecido preso por um laço de latão: parte de cima com largura w*0.28
  descendo até 60% da altura do vidro, parte de baixo w*0.16 até a base; profundidade 0.02 em e = 0.125 (na frente do vidro, atrás
  dos caixilhos). Cor única por casa (RNG local com a chave da casa: cx, cy, hw, hd), entre 3 materiais novos:
  `mat("Cortina", (0.58, 0.16, 0.24))`, `mat("CortinaAzul", (0.20, 0.30, 0.60))`, `mat("CortinaVerde", (0.18, 0.45, 0.36))`.
- **Trinco**: pequena peça de latão (0.04 x 0.03 x 0.06) na barra central em z.
- kwarg novo `curtains=True`; o moinho e a lucarna (dormer, w=0.55) chamam com `curtains=False`.

## 2. Porta (`door_at`, ramo não-ruína; o ramo RUIN fica igual)
- **Cobertura** (kwarg `canopy=True`; o moinho passa `canopy=False`): telhadinho de uma água sobre o arco. Topo das aduelas
  z_top = zb + rect + R + 0.30. Prancha de telhado (Telhado) com largura dw + 0.8, avanço 0.8 m para fora, espessura 0.08, caída de 20°
  para fora, encostada na parede em z_top + 0.35; filete de latão (0.04 alto) na borda da frente; viga de madeira na parede sob a
  prancha; 2 mãos-francesas de madeira (0.08 x 0.08) da parede em z_top - 0.25 até a prancha em e ≈ 0.6, em u ± (dw/2 + 0.30).
  Não pode encostar no lampião da Casa Grande (u = 1.2, z 2.4) nem nas janelas.
- **Ferragens**: espelho de fechadura de latão (0.07 x 0.02 x 0.13, com furo Escuro) 0.2 abaixo da argola; postigo na altura dos olhos
  (z = zb + rect*0.8, centro): moldura de latão 0.24 x 0.20 com fundo Escuro e 3 barras verticais de Ferro.
- Mantenha tábuas, faixas, rebites, argola, ombreiras, aduelas e degraus como estão.

## 3. Lampião (`lantern_wall`)
Substitua o cubo por um lampião de latão; o CENTRO DO VIDRO continua em `face_pt(face, hw, hd, u, z, 0.38)` (a luz da cena está lá):
- espelho de parede de latão (0.12 x 0.02 x 0.20) em z+0.38; braço de Ferro horizontal da parede até e = 0.40 em z+0.38; mão-francesa
  de Ferro da parede (z+0.05) até o braço (e ≈ 0.28); gancho curto de Ferro até o topo do lampião.
- corpo hexagonal (cilindros de 6 lados): tampa cônica de latão (r 0.15 -> 0.03, h 0.12) em z+0.21 com argola/pináculo pequeno;
  aro de latão (r 0.125, h 0.03) no topo e na base do vidro; vidro Janela (r 0.11, h 0.26) centrado em z; base de latão (r 0.13 -> 0.08,
  h 0.06) em z-0.16 e pingente cônico curto embaixo.

## 4. Cantoneiras de latão (`house`, se `timber`)
Nas 4 quinas, na altura da viga de base (base_h + 0.05) e da viga de topo (wall_h): par de placas de latão em L abraçando a quina
(cada placa 0.22 ao longo da face, 0.24 de altura, 0.025 de espessura, na frente do esteio: e ≈ 0.09) com 3 rebites de Ferro
(cilindro de 6 lados, r 0.018) por placa. Também na ala lateral da Casa Grande (é outro `house()`).

## 5. Calhas e condutor de cobre (`house`, só fora de RUIN, só no telhado principal da chamada)
- Calha: meia-cana de Cobre (cilindro 8 lados r 0.07) sob as duas bordas do beiral (o beiral corre em Y em x = cx ± (w/2 + oh);
  z do beiral = wall_h - oh*roof_h/(w/2) - 0.12; comprimento d + 2*oh), 3 suportes de Ferro por calha.
- Condutor: um por casa, na quina de trás do lado +X (y = cy + hd - 0.2): curva da calha até x = cx + hw + 0.12, tubo vertical de
  Cobre (r 0.055, 8 lados) até z = 0.25, sapata curta inclinada para fora; 3 abraçadeiras de latão (r 0.075, h 0.04) presas à parede.
  Confira que não cruza janela, porta (Casa da Roda tem porta no lado R em u=1.6), roda d'água, tanque de cristal nem canos existentes.

## Checagens (Blender, `.boss/det/`)
1. RANDSTATE (det-00) igual em TODOS os modelos.
2. Para os 7 FBX copiados: tris antes (HEAD do projeto) -> depois.
3. Renders EEVEE de dia, em `.boss/renders/det01-*.png`, ANTES|DEPOIS lado a lado, mesma câmera: frente da Casa Grande (porta +
   lampião + janelas), close de uma janela com floreira, quina com cantoneira e condutor, porta do moinho, uma casa destruída.

## Done when
`git status --short -- Assets/Art/Models/Vilarejo` mostra só `gerar_vilarejo.py` + os 7 FBX (e os arquivos já modificados antes),
nada novo; RANDSTATE igual; renders gerados.
