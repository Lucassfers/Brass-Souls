# det-02c — monte das floreiras sem cantos nus (edição mecânica)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar e copiar).

Em `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`, função `planter`, no laço que distribui os cartões
("Superfície de um meio-elipsoide"), troque SÓ estas duas linhas:
```
y = math.sin((i + 0.5) * 2.39996323) * math.sqrt(1 - x * x) * 0.92
local = Vector((x, y, math.sqrt(max(0, 1 - x * x - y * y))))
```
por:
```
y = math.sin((i + 0.5) * 2.39996323) * 0.92  # cobre a caixa inteira, inclusive as quinas
local = Vector((x, y, max(0.0, 1 - abs(x) ** 4 - abs(y) ** 4) ** 0.25))  # monte de topo achatado, não cúpula
```
Mais nada no arquivo.

Depois: gere em `Fonte~/_det_build`, confira RANDSTATE igual nos 27 modelos (scripts já existentes em `.boss/det/`), copie os 6 FBX das
casas e `SM_Floreira.fbx`, apague `_det_build`. Sem renders. Relatório: RANDSTATE e tris antes -> depois dos 7 FBX.
