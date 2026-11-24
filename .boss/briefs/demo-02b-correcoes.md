AUTORIZAÇÃO: há alterações locais do usuário (inclusive na Scene_World_02); trabalhe sobre elas. Mexa só no que este brief pede.

FERRAMENTAS: no `codex exec` só `execute_code` (e leituras do `unityMCP`) são aprovadas. Faça tudo por `execute_code`, em chamadas curtas, conferindo o console entre elas. O Editor deve estar com a Scene_World_02 aberta (abra se não estiver; se outra cena estiver suja, pare e informe). Não entre em Play.

Goal: Corrigir três problemas de leitura da história no grupo `História da Demo` da Scene_World_02, revisados nas capturas `UIReview/Visual/historia_03_batedor.png`, `historia_07_arena.png` e `historia_09_almas_libertadas.png`.

1. Batedor da Ordem parece inimigo (rosto branco, olhos verdes brilhando, igual aos Aldeões Desalmados).
   - NUNCA edite `Assets/Synty/PolygonFantasyHeroCharacters/Materials/FantasyHero.mat` (compartilhado com jogador e inimigos). Crie uma cópia `Assets/Art/Materials/NPC/Batedor_FantasyHero.mat` (`AssetDatabase.CopyAsset`) e aplique só nos renderers do batedor.
   - Na cópia: `_Color_Skin` pele morena quente (~0.78, 0.56, 0.42), `_Color_Hair` castanho escuro (~0.24, 0.15, 0.09), `_Color_Eyes` escuro. Ache o que brilha verde no rosto (parte com emissão, máscara, cor de olho) e remova o brilho. Cores de roupa: couro marrom e latão (`_Color_Primary`/metais) — nada que lembre os inimigos.
   - Se o preset 4 continuar com cara de morto-vivo, troque por outro preset de rosto humano visível (capuz ou elmo de latão são bem-vindos), mantendo o controller, os componentes e os textos do batedor.
   - A rocha preta atrás dele: troque por uma que leia como pedra cinza/fria nesta luz (ex.: `Assets/Synty/PolygonGeneric/Prefabs/Environment/SM_Gen_Env_Rock_0X.prefab`, se o material renderizar certo, ou um bloco com o material `Assets/Art/Environment/Materials/Stone Ruin.mat`). Nada de preto puro.
   - Lanterna: luz âmbar suave (não amarelo-esverdeada).

2. Frascos de alma da arena são poções vermelhas e o brilho azul some de dia.
   - Novo material `Assets/Art/VFX/StoryDemo/Frasco_Alma.mat` (URP Lit, emissão azul `#4D94FF` forte o bastante para ler de dia a ~20 m; vidro levemente translúcido se não atrapalhar). Use garrafas (`SM_Gen_Prop_Bottle_0X`) com esse material no lugar das poções vermelhas, escala ~1,6-2 para ler de longe. Mantenha um brilho suave em volta (pode reaproveitar `Eter_Suave.mat`).
   - Na libertação: os frascos inteiros + brilhos vão em `disableOnRelease` do `StoryDirector`; os frascos quebrados (`SM_Gen_Prop_Bottle_0X_Quebrado.asset`, já criados) ficam nos mesmos plintos, inativos, em `enableOnRelease`.
   - Âncoras e correntes da arena quase não aparecem: aumente (~1,5-2x) para lerem como correntes presas ao chão apontando para o orc, sem invadir o espaço de luta.

3. Almas libertadas fracas demais.
   - Em cada plinto: uma coluna de orbes azul-ciano (`#4D94FF` -> `#D1F0FF`) subindo 10-15 m em ~6 s, com rastro curto, aditivo/emissivo para ler de dia, mais um burst inicial. Máx. ~60 partículas por emissor. Continua one-shot e inativo no início (`enableOnRelease`).

Rules:
- Não altere nada fora do root `História da Demo`, exceto criar os 2 materiais novos. Não toque em `FantasyHero.mat`, scripts, prefabs de personagem, ProjectSettings. Nada de NetworkObject, nada de rebake. Total de luzes novas da demo continua <= 14, todas sem sombra.
- Nada de git além de `git status --short` para conferir.
- Salve a cena.

Capturas (mesmo método do brief anterior: câmera temporária com pós-processamento + RenderTexture; para a grama, `m_MainCamera` do `GrassComputeScript` + `Update`; apague a câmera depois). Em `UIReview/Visual/`:
- `historia_03b_batedor.png` — altura de jogador, a ~3 m, rosto legível.
- `historia_03c_comparacao.png` — batedor ao lado de um `Assets/Prefabs/Characters/Enemy.prefab` temporário (só visual: instancie, capture, APAGUE), para provar que não se confundem.
- `historia_07b_arena.png` — altura de jogador, entrando na arena, frascos e correntes legíveis.
- `historia_09b_almas.png` — mesmo ponto, almas ativas (use `ParticleSystem.Simulate(~2.5f)` antes de renderizar; desative de novo e reative os frascos depois).

Done when: console sem erros novos, cena salva, `git status --short` sem arquivos alterados fora de Scene_World_02 e dos materiais novos (os prefabs e scripts da tarefa anterior continuam como estavam). Responda com o que mudou em cada item, preset final, e os caminhos das capturas.
