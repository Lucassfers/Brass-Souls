# det-04b — batente da janela sem fresta (edição mecânica)

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar). Um Blender por vez, sem renders.

Problema (print do usuário): de frente aparece uma faixa afundada em volta do vidro. As tiras do vão (`reveals`, em `window()` de
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`, bloco "Fechar o vão entre a moldura antiga (e=.08) e a frente (e=.19)") têm
0.04 de largura, mas a moldura de trás vai até w/2 + 0.11; sobram 0.07 afundados.

Troque SÓ esse bloco para as tiras cobrirem a moldura inteira (mesma profundidade: e de 0.08 a 0.19, centro .135, espessura .11):
- laterais: `face_size(face, .11, .11, h)` em `u + s*(w/2 + .055)`;
- base: `face_size(face, w + .22, .11, .11)` em `z - h/2 - .055`;
- arco: 12 segmentos (em vez de 9) com raios `(w/2, w/2 + .11)`;
- sem arco: topo `face_size(face, w + .22, .11, .11)` em `z + h/2 + .055`.
Mantenha a troca de material `o.data.materials[0] = bar.data.materials[0]` e mais nada.

Depois: gere em `Fonte~/_det_build`, RANDSTATE igual nos 27 modelos, copie os 6 FBX das casas e `SM_Moinho_Vento.fbx`. Não apague
`_det_build` (o Claude apaga). Relatório: RANDSTATE e tris dos 7 FBX.
