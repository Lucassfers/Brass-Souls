# det-02d — floreira solta mais densa e terra escura (edição mecânica)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar e copiar).

Em `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`:
1. Logo após `mat("Terra", ...)`, acrescente: `mat("TerraVaso", (0.20, 0.14, 0.09), rough=1.0)`.
2. Na função `planter`, na linha da caixa de terra `box((w - 0.08, depth - 0.08, 0.04), (0, 0, soil_z), "Terra")`, troque `"Terra"` por
   `"TerraVaso"`.
3. Na função `planter`, troque `leaf_count = max(1, round(w * 42 * 1.8))` por
   `leaf_count = max(1, round(w * 42 * 1.8 * (1 if wall else 3)))  # a solta é vista de cima: precisa cobrir a terra`
   e `flower_count = max(1, round(w / 0.04))` por `flower_count = max(1, round(w / 0.04 * (1 if wall else 1.5)))`.
Mais nada.

Depois: gere em `Fonte~/_det_build`, confira RANDSTATE igual nos 27 modelos, copie os 6 FBX das casas e `SM_Floreira.fbx`, apague
`_det_build`. Sem renders. Relatório: RANDSTATE e tris antes -> depois dos 7 FBX.
