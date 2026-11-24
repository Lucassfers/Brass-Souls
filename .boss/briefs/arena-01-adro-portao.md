Goal: o Portão da Colheita ganha um adro de lajes à frente do pátio atual, para a estrada chegar nele de frente; nada mais do modelo muda.

Contexto: a árvore de trabalho tem muitas alterações locais do usuário; você está autorizado a trabalhar sobre elas (não reverta nada).
O gerador e o FBX do portão NÃO estão no git: faça backup antes de regerar.

Files (só estes):
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_portao_grande.py` (editar)
- `Assets/Art/Models/Vilarejo/Marcos/SM_Arena_Portao_Grande.fbx` e `Assets/Art/Models/Vilarejo/Fonte~/Portao_Grande.blend` (regerados pelo script)
- `UIReview/Backup/portao_antes_adro/` (backup), `UIReview/Tmp/portao_repro/` (rascunho), `UIReview/Visual/portao_adro/` (renders). UIReview/ é ignorada pelo git.

Blender: `D:\Steam\steamapps\common\Blender\blender.exe` (5.3), sempre `-b --factory-startup`.
Uso do script: `blender -b --factory-startup --python gerar_portao_grande.py -- <OUT> <caminho do gerar_vilarejo.py> <pasta de renders>`
(o FBX sai em `<OUT>/Marcos/`, o .blend em `<OUT>/Fonte~/`; o script imprime `TRIS <objeto> <n>` de cada malha).

Passos:
1. Backup: copie o FBX atual, o `.fbx.meta` e o `Portao_Grande.blend` para `UIReview/Backup/portao_antes_adro/`.
2. Reprodutibilidade (ANTES de editar): rode o script SEM mudanças com OUT = `UIReview/Tmp/portao_repro` (crie `Marcos/` e `Fonte~/` dentro),
   renders em `UIReview/Tmp/portao_repro/renders`. Num script Blender à parte (no rascunho), importe o FBX de backup e o do repro e compare,
   por objeto, triângulos e bounding box. Se algo divergir, PARE e relate (o FBX atual não veio deste script e regerar perderia algo).
3. Edite o script: logo DEPOIS do laço do "piso de lajes (túnel + pátio)" (o `while y < YF - 0.05:`), acrescente o adro com um gerador
   de aleatórios PRÓPRIO (`rf = random.Random(7)`), para não mudar a sequência do `random` global (o resto do modelo tem de sair idêntico):
   - 4 fileiras à frente do pátio, mesma grade do pátio: lajes 0,74 x 0,74, passo 0,78, colunas `x = -R - 0.4 + 0.78*i` (i = 0..9),
     material sorteado entre "PedraEscura", "BasaltoClaro", "BasaltoMedio", mesma forma de `box(...)` do pátio (altura `hh` 0,04–0,07, `bevel=0.02`).
   - Fileiras começam em y = -4.3 - 0.78*k para k = 1..4 (a mais à frente começa em y = -7.42; a de trás encosta no pátio em -4.3).
   - Largura escalonada, centrada no centro da grade: nº de lajes por fileira, da frente para trás: 6, 8, 10, 10
     (6 = colunas i = 2..7; 8 = i = 1..8; 10 = todas).
   - Ponta quebrada: nas duas fileiras da frente, a laje mais externa de cada lado falta com chance 0,4; as presentes dessas duas fileiras
     ficam levemente afundadas (hh 0,03–0,05) e tortas (`rot=(rf.uniform(-0.04,0.04), rf.uniform(-0.04,0.04), rf.uniform(-0.03,0.03))`).
     As 4 colunas centrais (i = 3..6) nunca faltam (é onde a estrada chega).
   - Comentário curto em português explicando o adro (a estrada chega de frente nele).
4. Rode o script de verdade: OUT = `Assets/Art/Models/Vilarejo`, renders em `UIReview/Visual/portao_adro/`.

Rules: não mexa em nenhum outro arquivo, cena ou prefab; não abra a Unity; sem commit; não apague nada fora de UIReview/Tmp.

Done when (relate os números):
- Triângulos de TODOS os objetos filhos (folhas, correntes, vegetação etc.) idênticos ao backup; só a malha principal `SM_Arena_Portao_Grande` aumentou.
- Bounding box da malha principal: o menor Y (Blender) passou de ≈ -4.3 para ≈ -7.42; o resto da caixa igual.
- Renders gerados em `UIReview/Visual/portao_adro/`.
