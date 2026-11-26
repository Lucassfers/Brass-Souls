# det-03b — terminar o det-03 (a execução anterior foi interrompida por falta de memória do sistema, não por erro)

Leia `.boss/briefs/det-00-contexto.md` e `.boss/briefs/det-03-vaso-e-cortina.md`. Na execução anterior você já criou
`Fonte~/gerar_texturas_vaso.py`, as texturas em `Materiais/` (`Vaso_Madeira`, `Vaso_Terra`, `Cortina_Tecido`, `Folha_Vaso`) e escreveu o
código em `gerar_vilarejo.py` (log: `.boss/logs/det-03.log`). Ela parou durante os renders; nenhum FBX foi copiado.

O PC está com pouca memória livre: rode UM Blender por vez e NÃO faça renders nesta execução (o Claude confere na Unity).

Faça:
1. Revise o diff de `gerar_vilarejo.py` contra os itens 2-4 do det-03 (uv_box, floreira de tábuas + terra + touceiras/pendentes/flores
   agrupadas + material e lista de folhas próprios, cortina com pregas + varão + laço + bandô) e complete o que faltar.
2. Apague `Assets/Art/Models/Vilarejo/Fonte~/_det_build/` e gere de novo nele.
3. RANDSTATE igual nos 27 modelos (scripts em `.boss/det/`).
4. Confira em Blender (sem render) que as tábuas e a terra têm UV com escala em metros e que o filho de folhas do vaso existe com
   normais customizadas e `LumpOcclusion`.
5. Copie os 6 FBX das casas e `SM_Floreira.fbx`; apague `_det_build`.

Relatório curto: arquivos, tris antes -> depois dos 7 FBX, RANDSTATE, e a lista EXATA dos nomes de material novos/alterados no FBX
(ex.: `M_Vil_MadeiraVaso`) e dos filhos novos (ex.: `SM_<modelo>_FolhasVaso`) para o remap na Unity.
