# hera-02 — hera em tufos de folhagem anime (técnica das árvores Genshin), em manchas que contornam janelas e porta

## Contexto e autorização
Projeto Unity `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque de branch). Alterações locais de outra
tarefa (otimização) são CONHECIDAS e AUTORIZADAS: preserve, não mexa, não pare por causa delas. Nada de commit/push/add/reset/checkout/stash.
Nunca altere Library/, Temp/, Logs/, obj/. Não salve cenas. Não entre em Play Mode.
Blender: `D:\Steam\steamapps\common\Blender\blender.exe` (5.3), `-b --factory-startup`. Gerador:
`Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`, uso `blender -b --factory-startup --python gerar_vilarejo.py -- <OUT>`
(OUT absoluto dentro de `.../Assets/...`; o .blend vai para `<OUT>/Fonte~`).
Unity Editor: das ferramentas unityMCP só `execute_code` funciona para você; faça tudo em C# de Editor por ela.
`ready_for_tools: false`/`stale_status` NÃO bloqueia; confira `EditorApplication.isPlaying`/`isCompiling` via execute_code.
Se `isPlaying` for true, NÃO mexa na Unity: faça só a parte Blender e relate.

## Histórico (leia `.boss/briefs/hera-01-gerador.md` e `hera-01b-cheia-e-iluminada.md`)
A `ivy()` atual (versão 01b) faz folhas geométricas de 6 tris numa coluna de ±0,30 m. Na Unity virou uma "lagarta" verde fina,
reta e com cara de papel amassado (`UIReview/Visual/hera-unity-perto-b.png`). O usuário rejeitou ela e a original. As árvores
Genshin (aprovadas pelo usuário) usam cartões de folha com textura + shader `BrassSouls/Environment/Anime Foliage` + normais copiadas
de esferas por tufo: `ArtSource/Trees/build_genshin_tree.py` (`sample_cards`, `build_leaves`, `export_fbx`). Copie essa técnica.

## Goal
Hera = manchas de folhagem fofa (tufos, como a copa das árvores Genshin) presas à parede, com um monte mais cheio no pé, subindo e
abrindo em leque, contornando janelas, porta, lampião e floreiras (nunca cobrindo), com alguns ramos aparecendo nas bordas.

## Files (só estes)
- `Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py`: `ivy()`, `finish_model()` (juntar a hera), registro de aberturas em
  `window()`, `door_at()` (os dois ramos, inclusive o de RUIN que dá `return` cedo), `lantern_wall()`, `flower_box()`; linhas de material.
- Os 6 FBX das casas (`SM_Casa_Pequena`, `SM_Casa_Grande`, `SM_Casa_Roda_Dagua` e os `_Destruida`) e os SEUS `.meta`
  (só o remap de material em `externalObjects`).
- Novo: `Assets/Art/Models/Vilarejo/Materiais/M_Vil_HeraFolhas.mat` (+ .meta gerado pela Unity).
- Temporários `Fonte~/_hera_antes/`, `Fonte~/_hera_depois/` (apagar no fim); scripts em `.boss/hera/`; renders `.boss/renders/hera2-*.png`.
NÃO substitua `Fonte~/Vilarejo_Steampunk.blend` nem outros FBX.

## Gerador
1. **Sorteio global intocado**: mantenha na `ivy()` o consumo do `random` global igual ao laço antigo (já está) e o RNG próprio com o
   mesmo seed. O registro de aberturas NÃO pode chamar `random`.
2. **Registro de aberturas** `OPEN = []` (limpar em `finish_model` junto de `HOUSE_FP.clear()`): cada chamada guarda a caixa em
   coordenadas de mundo (cantos via `face_pt`, e de -0.1 a 0.7 da parede) com folga:
   janela: lateral w/2+0.18, z de z-h/2-0.30 até z+h/2+(w/2 se arched)+0.15; porta: lateral dw/2+0.40, z de 0 até dh+0.45;
   lampião: u±0.30, z-0.35..z+0.50; floreira: lateral w/2+0.10, z-0.20..z+0.55.
3. **Forma da mancha** (por chamada de `ivy`): pé em (u, z0). Silhueta: monte no pé (z0..z0+0.8) com meia-largura 0.55-0.75;
   acima abre até 0.8-1.1 perto do meio e afina para 0.3-0.5 perto de z1; borda irregular por ruído suave do rng; presa a
   |a| ≤ span-0.12. 2-3 ramos principais + galhos laterais crescem dentro dessa silhueta; passo que entraria numa caixa de
   `OPEN` desvia; bloqueado, para. Ramos continuam como fitas de material Tronco no `VEG` (como hoje).
4. **Tufos** (elipsoides achatados contra a parede): ao longo dos ramos, a cada 0.22-0.30 m; raio r 0.30-0.42 no monte do pé
   (+3-5 tufos extras em z0-0.1..z0+0.5), 0.22-0.32 mais acima, 0.15-0.20 nas pontas; profundidade (para fora) 0.5r; centro em
   e = 0.3r + 0.04 (+0.06 abaixo de bh+0.05). Descarte o tufo se o disco (centro ± 0.85r na parede) tocar uma caixa de `OPEN`.
5. **Cartões** (técnica das árvores): por tufo ~40*(r/0.35)² cartões (mín. 10); quad de 0.30-0.40 m (pontas 0.24-0.30) centrado
   num ponto da metade externa do elipsoide (normal·n > 0.1), orientação aleatória como nas árvores; UV 0..1; descarte cartão
   com centro dentro de `OPEN` (+0.05) e empurre/descarte vértice a menos de 0.02 m da parede. Normais customizadas
   (`normals_split_custom_set`, faces `use_smooth=True`) = normalize(0.7*normal do elipsoide no centro do cartão + 0.3*n).
   Cor de vértice "LumpOcclusion" (FLOAT_COLOR, CORNER) como nas árvores: ~0.55 no fundo/perto da parede -> 1.0 na casca externa.
   Teto: 600 cartões por chamada de `ivy`.
6. Cartões vão para uma lista nova `HERA` (não `VEG`, não `CUR`). Em `finish_model`, depois do join do `VEG`: se `HERA`, juntar em
   `SM_<nome>_Hera` (filho do root; origem no 0,0,0 como `_join`), `HERA.clear()`. Material novo `mat("HeraFolhas", (0.30, 0.58, 0.24))`.
   Remova as folhas geométricas de 6 tris da 01b e o material `Hera` se ficar sem uso.
7. **Normais no FBX**: o export das casas usa `mesh_smooth_type="FACE"`. Verifique reimportando no Blender que `SM_*_Hera` mantém as
   normais customizadas (tolerância 1e-3). Se não mantiver, troque para `"OFF"` SOMENTE se as normais dos demais objetos saírem
   idênticas às do HEAD; senão pare e relate.

## Checagens (Blender, script em `.boss/hera/`)
"Antes" = gerador do HEAD (`git show HEAD:<caminho>`), FBX de referência = `git show HEAD:<fbx>` (os do projeto já foram trocados).
(a) gerador do HEAD == FBX do HEAD nas 6 casas (vértices, tris, bbox, materiais);
(b) antes == depois em TODOS os objetos exceto `*_Vegetacao` e `*_Hera`, incluindo um digest das normais;
(c) por casa: cartões de hera, tris de `*_Hera` e `*_Vegetacao`; nenhum centro de cartão dentro de caixa de `OPEN` (imprimir 0).
Se (a) ou (b) falhar, não copie nada para o projeto: pare e relate.

## Unity (só se `isPlaying == false`)
8. Criar `M_Vil_HeraFolhas.mat`: shader `BrassSouls/Environment/Anime Foliage`, `_LeafCards`=1 + keyword `_LEAF_CARDS`,
   `_BaseMap` = `Assets/Art/Materials/LeafTexture2.png`, `_Cutoff` 0.5, `_Cull` 0, `_VertexOcclusion` 0.6,
   `_BaseColor` (0.13, 0.40, 0.20), `_TopColor` (0.55, 0.80, 0.28), `_ShadowColor` (0.10, 0.38, 0.33), `_CrownBase` 0.3,
   `_CrownHeight` 4.5, `_WindStrength` 0.002, `_WindSpeed` 0.6; o resto igual a `Assets/Art/Environment/Trees/Arvore Genshin Folhas.mat`.
9. Nos 6 ModelImporters: `AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "M_Vil_HeraFolhas"), mat)` e
   `SaveAndReimport()`. Nenhum outro remap.
10. Conferir no `SM_Casa_Grande.fbx` importado: filho `SM_Casa_Grande_Hera` com o material novo, mesh com
    `HasVertexAttribute(VertexAttribute.Color)` e normais. Ler o console (`read_console` não funciona para você: use
    `LogEntries` por reflexão ou só relate que não leu).

## Renders (Blender, poucos)
`.boss/renders/hera2-casa-grande.png` e `hera2-casa-pequena-destruida.png` (antes = HEAD | depois, mesma câmera, close 3/4 das
paredes com hera) e `hera2-geral.png`. Os cartões no Blender podem usar a textura `LeafTexture2.png` com alpha clip para o preview.

## Done when
- `git status --short -- Assets/Art/Models/Vilarejo` mostra: `gerar_vilarejo.py`, os 6 FBX e os 6 .meta modificados e o
  `Materiais/M_Vil_HeraFolhas.mat`(+.meta) novo. Nada mais.
- (a), (b), (c) passam; normais da hera verificadas; remap aplicado.

## Relatório final (curto)
Arquivos; resultado de (a)/(b)/(c); smooth type usado; valores antigos->novos do .meta; o que não conseguiu fazer.
