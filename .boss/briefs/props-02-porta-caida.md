# props-02 — porta caída das ruínas: deitar no chão (gerador Blender)

Leia antes `.boss/briefs/det-00-contexto.md` (regras, Blender, OUT temporário, RANDSTATE, hera intocável). Referência RANDSTATE:
`.boss/det/head-randstate.txt` (os 27 têm de bater). NÃO use o Unity Editor (outro agente está nele); não mexa em cena, `.meta`,
`.mat`.

## Problema
Na Scene_World_02 a porta caída do `SM_Casa_Grande_Destruida` está no ar: ponta de fora 0.18 m acima do chão, ponta de dentro
0.59 m (medido na Unity; o usuário reclamou de "props flutuando"). Origem: `door_at(...)`, ramo `if RUIN:` em
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (~linha 1042):
`o = box(face_size(face, dw, 0.08, dh - 0.3), face_pt(face, hw, hd, u + 0.25, 0.32, 0.95, cx, cy), "Porta")` com
`o.rotation_euler = (-1.4, 0, 0.35)` (FB) / `(0, 1.4, 0.35)` (RL). A soleira de `Pedra` logo abaixo (`face_pt(..., 0.06, 0.25)`,
0.12 de altura) tem topo em z=0.12.

## Fazer
1. Mude SÓ a altura do centro e a inclinação dessa porta (mantenha o centro em planta, a rotação em planta 0.35, o tamanho, o
   material e o `nocut`): a porta tem de ficar DEITADA, a ponta de fora com a face de baixo em z = -0.03 (encostada no chão, afunda
   3 cm) e a ponta de dentro apoiada no topo da soleira (z ≈ 0.12) ou no chão se a soleira não estiver embaixo dela. Calcule ângulo e
   z a partir de `dh - 0.3`, da espessura 0.08 e da posição da soleira (fórmula no código, não número mágico por casa). Vale para as
   duas orientações (FB e RL) e para todas as ruínas que chamam `door_at`.
2. Nada de `random` novo; nenhuma outra peça muda.

## Files
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py` (só o ramo RUIN de `door_at`).
- Copiar para `Assets/Art/Models/Vilarejo/` SÓ os FBX `*_Destruida` cuja geometria mudou (compare os meshes do OUT temporário com os
  atuais: vértices por material; só a geometria `Porta` pode diferir). Scripts/logs em `.boss/props/`.

## Done when
1. RANDSTATE dos 27 = `.boss/det/head-randstate.txt`.
2. Para cada ruína copiada: z mínimo dos vértices da porta = -0.03 ± 0.01; z máximo ≤ 0.25; a porta não atravessa parede (nenhum
   vértice da porta dentro do volume das paredes da casa além de 2 cm) — imprima a prova.
3. Comparação de geometria: em cada FBX copiado, todos os materiais exceto `Porta` idênticos aos atuais (contagem e posições);
   FBX não copiados idênticos (prove com o mesmo script).
4. Render EEVEE antes|depois da porta da `SM_Casa_Grande_Destruida` em `.boss/props/porta-*.png` (vista rasante a 4 m).
5. Relatório curto: FBX copiados, tris antes -> depois, provas. Apague o OUT temporário.

## Decisão do Claude (resposta à sua pergunta da 1ª rodada, ver fim de `.boss/logs/props-02.log`)
AUTORIZADO deslocar o centro da porta para FORA da casa (só na direção da normal da fachada), o mínimo para que a ponta de dentro
fique apoiada no topo da soleira de `Pedra` (entre 0.02 e 0.45 m para fora da face da parede, z≈0.12) e nenhum vértice entre na
parede/fundação. Mantenha a rotação em planta 0.35 e o deslocamento lateral (`u + 0.25`). A ponta de fora continua com a face de
baixo em z=-0.03. Calcule o recuo pela projeção do meio-comprimento na normal (com a rotação em planta), não por número fixo.
