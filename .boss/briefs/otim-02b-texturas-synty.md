Correção do otim-02: o relatório disse que trocou `maxTextureSize` nos 3 .meta da Synty, mas os arquivos NÃO mudaram (git status limpo neles).

Files (só estes):
- `Assets/Synty/PolygonGeneric/Textures/Generic_Normals_01.png.meta`
- `Assets/Synty/PolygonGeneric/Textures/Emissive/Generic_Emissive_01_A.png.meta`
- `Assets/Synty/PolygonGeneric/Textures/Alts/Generic_01_A.png.meta`

Em cada um, no bloco `platformSettings` com `buildTarget: DefaultTexturePlatform` (por volta da linha 70), troque `maxTextureSize: 4096` por `maxTextureSize: 2048`.
Nada mais. Não use a Unity.

Done when: `git diff --stat` mostra esses 3 arquivos com 1 linha alterada cada, e `git diff` mostra só `-    maxTextureSize: 4096` / `+    maxTextureSize: 2048`.
Cole a saída do `git diff --stat` no relatório.
