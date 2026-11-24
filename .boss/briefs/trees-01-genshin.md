# trees-01-genshin — árvores anime estilo Genshin (só código, sem aplicar no mapa)

Autorizado trabalhar sobre a árvore suja. Sem git add/commit/checkout/reset. Não use Unity/MCP.
Edite SOMENTE `Assets/Art/Environment/Shaders/AnimeFoliage.shader` e `Assets/Art/Environment/Trees/Editor/AnimeTreeBuilder.cs`.

Contexto: protótipo de árvores anime (copas Redonda A/B e Pinheiro Anime) gerado pelo menu
`Tools/Brass Souls/Árvores Anime/Gerar`. Revisão anterior: copas grandes demais na escala das instâncias do terreno
(tapam a vila vista do alto). O usuário quer estilo Genshin Impact.

Tarefas:
1. Builder: reduzir o tamanho das copas para ~0,65 do atual (raio/escala dos blobs), mantendo altura do tronco
   proporcional (árvore total ~0,75 da altura atual). Copas com mais "tufos": 5–8 blobs menores e sobrepostos em vez
   de poucos grandes, contorno ondulado na silhueta (como folhagem de Genshin), sem ficar facetado.
2. Shader AnimeFoliage (estilo Genshin):
   - difusa toon em 2–3 faixas macias; sombra da copa tingida de verde-azulado frio saturado (não preta/cinza);
   - gradiente vertical da copa (base mais escura e fria, topo mais claro e amarelado);
   - brilho translúcido quando contra o sol (subsurface simples) nas bordas;
   - rim light suave pelo céu;
   - opcional: recorte de borda com textura de ruído procedural (alpha clip) para silhueta de folhas, com toggle
     `_LeafCutout` (default ligado, força moderada) — se fizer, garantir que ShadowCaster e DepthOnly usem o mesmo clip.
   Preservar passes existentes (sombra, profundidade, compatibilidade com Terrain trees/URP).
   Defaults das propriedades já devem dar o visual bom. Sem palavras reservadas de HLSL (`point`, `line`, `sample`...).
3. Não altere TerrainData, cenas, nem os prefabs/.asset gerados (serão regenerados pelo menu na Unity).

Ao final: releia procurando erros de compilação C#/HLSL, e descreva o que mudou e quais propriedades novas existem.
