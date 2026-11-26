# det-02e — folhas das floreiras preenchendo o volume (edição mecânica)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar e copiar).

Problema (`UIReview/Visual/det5-floreira-ponta.png`): o monte é uma tampa de folhas flutuando acima da caixa, com vão embaixo, porque os
cartões ficam só na casca de cima do monte.

Em `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`, função `planter`, no laço de distribuição, logo DEPOIS da linha
`local = Vector((x, y, max(0.0, 1 - abs(x) ** 4 - abs(y) ** 4) ** 0.25))  # monte de topo achatado, não cúpula`, acrescente:
```
            if kind == "folhas":
                local.z *= rng.uniform(0.15, 1.0)  # folhas no volume todo: o monte nasce da terra, sem vão
```
(mesma indentação da linha `local = ...`). Mais nada.

Depois: gere em `Fonte~/_det_build`, confira RANDSTATE igual nos 27 modelos, copie os 6 FBX das casas e `SM_Floreira.fbx`. Sem
renders. Não precisa apagar `_det_build` (o Claude apaga). Relatório: RANDSTATE e tris dos 7 FBX.
