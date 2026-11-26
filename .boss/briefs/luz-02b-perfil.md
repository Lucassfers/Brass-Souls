# luz-02b — devolver o `Noite Profile.asset` original e dar nome próprio ao perfil novo

Mesmas regras de `.boss/briefs/luz-02-noite.md` (leia: branch, só `execute_code` na Unity, C# 6, sair do Play).

## Problema
No luz-02 o `AssetDatabase.CopyAsset` sobrescreveu `Assets/Art/Environment/Atmosphere/Noite Profile.asset`, que JÁ EXISTIA no git
(GUID original `a03e713073e2c7f489b1d17665aa5c45`, conteúdo noturno próprio). Agora o arquivo tem o conteúdo novo e o GUID
`0acdf1b073a0b71468e915542c8c0522`, que é o que a `Scene_World_02` referencia no `Atmosphere - Noite/Global Volume`.

## Fazer (nesta ordem)
1. Na Unity: `AssetDatabase.MoveAsset("Assets/Art/Environment/Atmosphere/Noite Profile.asset",
   "Assets/Art/Environment/Atmosphere/Noite Vila Profile.asset")` (mantém o GUID 0acdf…; a cena continua apontando para ele).
   Troque o `name` do objeto para `Noite Vila Profile`, `EditorUtility.SetDirty`, `AssetDatabase.SaveAssets`.
2. AUTORIZADO pelo Claude: recriar o original a partir do HEAD, SÓ estes 2 arquivos:
   `git show "HEAD:Assets/Art/Environment/Atmosphere/Noite Profile.asset" > "Assets/Art/Environment/Atmosphere/Noite Profile.asset"`
   e o mesmo para o `.meta` (use bytes exatos; confira com `git diff --quiet -- <arquivo>` = sem diferença). Nada de checkout/reset.
3. Na Unity: `AssetDatabase.Refresh()`. Confira: `AssetDatabase.AssetPathToGUID` do original = a03e…, do novo = 0acdf…; o
   `Global Volume` de `Atmosphere - Noite` na cena usa `Noite Vila Profile`; Bloom do novo = 0.7 / threshold 0.85.
   Não precisa salvar a cena (a referência é por GUID) — se o Editor marcar a cena suja, salve.

## Files
`Assets/Art/Environment/Atmosphere/Noite Profile.asset` (+ .meta) restaurados; `Noite Vila Profile.asset` (+ .meta) novo.

## Done when
`git status --short -- "Assets/Art/Environment/Atmosphere/"` mostra só `?? Noite Vila Profile.asset(.meta)` (o original sem
diferença); GUIDs conferidos; console sem erros novos.
