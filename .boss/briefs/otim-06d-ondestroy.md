Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: ao destruir o personagem, `SkinnedMeshMerger` só libera a malha gerada. Hoje `OnDestroy()` chama `ReleaseMerge()`, que religa
as partes, desativa/destrói o `Merged Body` e faz `Animator.Rebind()` num objeto que está sendo destruído (trabalho inútil, com risco
de log durante a troca de cena).

Files (só este): `Assets/Scripts/Character/SkinnedMeshMerger.cs`

Mudança: o corpo de `OnDestroy()` passa a ser apenas
`if (mergedMesh != null) ReleaseObject(mergedMesh);` (os GameObjects filhos já são destruídos junto com o personagem).
`ReleaseMerge()` continua igual e continua sendo usado por `Merge()`.

Done when: `AssetDatabase.Refresh()` e `EditorUtility.scriptCompilationFailed == false` via `execute_code`; `git diff` do arquivo
mostra só essa troca a mais.
