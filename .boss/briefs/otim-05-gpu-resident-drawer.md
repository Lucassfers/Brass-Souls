Leia antes: `.boss/briefs/otim-00-contexto.md`.

Goal: ligar o GPU Resident Drawer (GRD) e o GPU occlusion culling nos três URP assets de PC, para cortar o custo de CPU dos draw calls
de MeshRenderer. O Claude mede depois em Play Mode e decide se fica; por isso cada alteração precisa ser fácil de reverter.

Files (só estes):
- `Assets/Settings/PC_RPAsset.asset`, `PC_RPAsset_Medio.asset`, `PC_RPAsset_Baixo.asset`
- `ProjectSettings/GraphicsSettings.asset`
- `ProjectSettings/ProjectSettings.asset` SOMENTE se a evidência do passo 1 exigir desligar o static batching
NÃO mexa em Mobile_RPAsset, renderers, shaders, cenas ou prefabs.

1. Investigue antes de mudar (leitura em `Library/PackageCache/com.unity.render-pipelines.core*` e `...universal*`, sem editar):
   - requisitos para o GRD ficar ativo no URP 17.3 (Forward+, SRP Batcher, variantes BatchRendererGroup "Keep All", etc.)
     e onde o código desliga o GRD em silêncio;
   - o que acontece com renderers que usam static batching (a Scene_World_02 tem 197 MeshRenderers com Batching Static) e
     com shaders sem DOTS instancing. Shaders usados na cena: URP/Lit, Synty/Generic_Standard, Synty/POLYGON_CustomCharacters,
     Stylized Water 3/Standard, BrassSouls/Environment/* (`Assets/Art/Environment/Shaders`) e `Shader Graphs/Environment_Colorize_shader`.
     Diga quais ficam de fora do GRD (caem no caminho normal) e se isso gera erro ou só aviso.
   - Árvores do terreno: depois do LOD (otim-01) elas ainda geram ~2.700 dos ~5.250 draw calls (1.424 instâncias, 2 renderers cada,
     shader `BrassSouls/Environment/Anime Foliage` com instancing ligado, mas o SRP Batcher desenha uma a uma). Descubra no código
     do pacote/engine se o GRD do 6000.0.70 atende árvores de terreno. Se não atender, só liste 2–3 opções com custo e risco
     (por exemplo: unir tronco e folhas num material; converter árvores em GameObjects; impostor), sem implementar.
2. Aplique, via `execute_code` (propriedades/SerializedObject; confira os enums por reflexão):
   - nos 3 PC_RPAsset: GRD = Instanced Drawing; GPU occlusion culling ligado;
   - em GraphicsSettings: variantes BatchRendererGroup = Keep All;
   - static batching: desligue no Standalone só se o passo 1 provar que ele tira objetos do GRD. Caso contrário, não mexa.
3. Confirme por código que `GPUResidentDrawer` reporta suporte/ativo no Editor (há API/log de diagnóstico no core; use a que existir).

Done when:
- O relatório lista, com arquivo e linha do código-fonte do pacote, os requisitos e as exclusões encontradas, além dos campos alterados (antigo -> novo).
- `EditorUtility.scriptCompilationFailed == false` e `git status --short` mostra só arquivos de Files.
