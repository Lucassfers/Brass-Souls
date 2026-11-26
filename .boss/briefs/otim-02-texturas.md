Leia antes: `.boss/briefs/otim-00-contexto.md`. Esta tarefa NÃO usa a Unity nem o unityMCP: só edita texto de arquivos .meta.

Goal: reduzir a memória de texturas, editando só as opções de importação.

Files (só estes .meta):
- `Assets/Synty/PolygonGeneric/Textures/Generic_Normals_01.png.meta`
- `Assets/Synty/PolygonGeneric/Textures/Emissive/Generic_Emissive_01_A.png.meta`
- `Assets/Synty/PolygonGeneric/Textures/Alts/Generic_01_A.png.meta`
- `Assets/Art/Environment/Textures/Stone_Floor_Normal.png.meta`
- `Assets/Art/Environment/Textures/Stone_Floor_Albedo.png.meta`
- `.meta` de PNGs em `Assets/Art/UI/BrassSouls/Sprites/HUD/` que hoje estão sem compressão E cuja largura e altura são múltiplas de 4
  (leia as dimensões do PNG pelo cabeçalho IHDR com Python; BC não comprime tamanhos fora de múltiplos de 4, então esses ficam como estão).

O que mudar (em cada bloco de `platformSettings` com `buildTarget: DefaultTexturePlatform` e `buildTarget: Standalone`, se existir):
- Synty (3 arquivos): `maxTextureSize: 4096` -> `2048`. Mais nada.
- Stone_Floor (2) e HUD elegíveis: `textureCompression: 0` -> `2` (alta qualidade = BC7 no PC). Se o bloco tiver `overridden: 1`
  e `textureFormat` não comprimido (3, 4 ou 5), troque o formato para `-1`. Não mexa em `textureType`, sprites, mipmaps, sRGB ou tamanho.

Done when:
- `git diff --stat` mostra só esses .meta; `git diff` mostra só as linhas citadas acima.
- Relatório: tabela arquivo | campo | antes -> depois, e a lista de PNGs do HUD que ficaram sem compressão por tamanho não múltiplo de 4 (com as dimensões).
