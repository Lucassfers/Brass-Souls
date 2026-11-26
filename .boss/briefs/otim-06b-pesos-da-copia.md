Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: a mescla de `SkinnedMeshMerger` precisa funcionar em BUILD, onde as malhas Synty não são legíveis
(`ModularCharacters.fbx` tem `isReadable = false`; o Editor deixa ler mesmo assim, por isso o seu teste passou).

Files (só este): `Assets/Scripts/Character/SkinnedMeshMerger.cs`

Problema: em `BuildMesh`, os pesos vêm de `original.GetBonesPerVertex()` / `original.GetAllBoneWeights()` (a malha NÃO legível).
Em build isso volta vazio, cai em "Pesos ausentes" e a mescla nunca acontece (só o fallback).

Mudança mínima:
- Ler os pesos da malha legível que já existe no laço (`mesh`, que é a cópia de `ReadGpuMesh` quando `original` não é legível).
  A cópia já carrega os atributos BlendWeight/BlendIndices dos vertex streams.
- Mantenha `original.bindposes` (bindposes não dependem de Read/Write). Se a sua verificação mostrar o contrário, diga no relatório.
- Não mude mais nada no comportamento.

Done when (`execute_code`, sem Play Mode, cena temporária aditiva fechada sem salvar, como no otim-06):
- Para cada SMR ativa do Player e do Enemy: `ReadGpuMesh(original)` (via reflexão) devolve `GetBonesPerVertex` e `GetAllBoneWeights`
  idênticos aos da original (contagem, índices de bone e pesos com tolerância 1e-6). Mostre o total comparado.
- O teste do otim-06 roda de novo e passa: 1 SMR nova, vértices = soma, erro de skin < 1 mm em 50 vértices.
- `EditorUtility.scriptCompilationFailed == false`; `git status --short` sem arquivos novos além dos já existentes.
