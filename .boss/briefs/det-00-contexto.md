# Contexto comum — detalhes das casas do vilarejo (24/11/2026)

Projeto Unity `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque de branch). A árvore de trabalho tem
alterações locais de outras tarefas (otimização e hera das casas): CONHECIDAS e AUTORIZADAS. Preserve, não mexa, não pare por causa
delas. Nada de commit/push/add/reset/checkout/stash. Nunca altere Library/, Temp/, Logs/, obj/. Não use o Unity Editor (o Claude faz
a parte da Unity e as capturas).

Blender: `D:\Steam\steamapps\common\Blender\blender.exe` (5.3), sempre `-b --factory-startup`.
Gerador: `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`; uso `blender -b --factory-startup --python gerar_vilarejo.py -- <OUT>`
(OUT absoluto DENTRO de `.../Assets/...`; o .blend vai para `<OUT>/Fonte~`). Rode sempre num OUT temporário
`Assets/Art/Models/Vilarejo/Fonte~/_det_build/` e copie para `Assets/Art/Models/Vilarejo/` SÓ os FBX listados no seu brief; apague o
temporário no fim. NÃO substitua `Fonte~/Vilarejo_Steampunk.blend` nem outros FBX.

## Direção de arte (design.md, seção do mundo; referência `Docs/vila_hub.png`)
Mundo colorido, low poly, linguagem anime; steampunk é ACENTO construído sobre um mundo natural: latão/cobre em peças com função
(dobradiças, cantoneiras rebitadas, calhas, lampiões), nunca engrenagem solta "de enfeite". Chanfros grossos em vez de detalhe fino;
cilindros com 6-12 lados. Nada de laranja/sépia dominante. Materiais do gerador: `mat(...)` no topo (Latao, Cobre, Ferro, Madeira,
MadeiraClara, Pedra, PedraEscura, Telhado, Janela (emissivo), Porta, PortaEscura, Escuro, Terra...). Use `box`, `cyl`, `prism`,
`mesh_obj`, `face_pt`, `face_size` (peças vão para `CUR` e entram no mesh estático da casa; em ruína o `SWAP` troca materiais sozinho).

## Regra obrigatória: sorteio global intocado
O vilarejo usa `random.seed(7)` global; todo modelo depois do seu ponto de mudança depende da sequência. Toda aleatoriedade NOVA usa
um RNG local (`random.Random("<chave determinística>")`). Se você remover ou trocar código que chamava `random.*`, mantenha um "burn"
que faça EXATAMENTE as mesmas chamadas na mesma ordem (ex.: `ivy()` já faz isso). Prova: acrescente em `finish_model` um log
`print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])` (import hashlib no topo), gere uma
cópia do gerador do HEAD (`git show HEAD:...`) com a MESMA linha em `.boss/det/`, rode os dois e compare: todos os RANDSTATE iguais.

## Hera (não mexer)
`ivy()` e o registro `OPEN` (`_open`) foram aprovados pelo usuário. Não mude a assinatura, a lógica nem as caixas de `OPEN`
(a hera usa essas caixas; mudar move a hera). Peças novas perto de porta/janela não devem invadir a hera existente.

## Relatório final (curto)
Arquivos; o que fez em cada item; resultado da checagem RANDSTATE; tris dos FBX copiados antes -> depois; o que não fez.
