# det-03e — hastes das flores sem bpy.ops (o gerador ficou lento demais) + gerar e copiar

Leia `.boss/briefs/det-00-contexto.md` (regras, RANDSTATE, onde gerar/copiar).

## Diagnóstico (feito pelo Claude com faulthandler)
O gerador não termina a Casa Grande em 9 min: preso em `planter()` -> `stem()` -> `cyl()` -> `bpy.ops.mesh.primitive_cylinder_add`.
Cada haste de flor vira um objeto criado por operador; `bpy.ops` fica mais lento a cada objeto na cena (quadrático). Antes era ~1m40s.

## Mudança em `planter()` (`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`)
Reescreva SÓ `stem(p, q, r=.004)` para NÃO criar objeto: ela acumula um prisma de 6 lados (de p a q, raio r, tampas opcionais) em
listas locais da chamada de `planter` (vértices, faces, e por canto: UV fixo (.25, .28) e `LumpOcclusion` igual ao que `stem` grava
hoje). No fim de `planter`, se houver hastes, crie UM objeto mesh com material `FolhasVaso` (mesmas camadas "UVMap" e
`LumpOcclusion`) e trate-o exatamente como os objetos de haste são tratados hoje (mesma lista, mesmo espaço local -> `transform`,
mesma flag `vaso_world`), para o join final sair igual. Geometria visualmente equivalente; nenhum `bpy.ops` dentro do laço das hastes.
Não use `random` global (só o `rng` local, nas mesmas chamadas de hoje, para as flores não mudarem de lugar).

## Gerar e copiar (o det-03d e o det-04b já estão no código e ainda não foram gerados)
- OUT dentro de `Assets/Art/Models/Vilarejo/Fonte~/` (`_det_build/` atual, `_det_head/` para a cópia do HEAD); Blender disparado com
  `Start-Process ... -PassThru` (sem `-Wait`) e acompanhado com comandos curtos; um Blender por vez. Confirme que o gerador atual
  termina em poucos minutos.
- RANDSTATE igual nos 27 modelos; grave os do HEAD em `.boss/det/head-randstate.txt`.
- Copie os 6 FBX das casas, `SM_Floreira.fbx` e `SM_Moinho_Vento.fbx`. Apague `_det_head`; deixe `_det_build` (o Claude apaga).
Relatório curto: tempo de geração antes/depois, RANDSTATE, tris dos 8 FBX.
