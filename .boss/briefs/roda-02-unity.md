# roda-02 — Unity: materiais, cascata animada, respingos e giro da roda d'água

Projeto `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque). A árvore tem alterações locais de outras
tarefas: CONHECIDAS e AUTORIZADAS; não mexa nelas nem pare por causa delas. Nada de commit/push/add/reset/checkout/stash. Nunca
altere `Library/`, `Temp/`, `Logs/`, `obj/`. Não instale pacotes.

Unity Editor: das ferramentas unityMCP só `execute_code` funciona para você; faça tudo em C# de Editor por ela (AssetDatabase,
ModelImporter, PrefabUtility, EditorSceneManager...). `ready_for_tools: false`/`stale_status` em `mcpforunity://editor/state` NÃO
bloqueia: confira `EditorApplication.isCompiling`/`isPlaying`. Se estiver em Play, saia (`EditorApplication.isPlaying = false`) e
espere antes de mexer na cena. O compilador do `execute_code` pode ser C# 6 (sem funções locais, use `UnityEngine.Object`).

## Contexto
O brief anterior (`.boss/briefs/roda-01-gerador.md`, leia) refez no gerador a Casa da Roda: tanque de pedra com água funda (filho
`SM_Casa_Roda_Dagua_AguaTanque`, material `M_Vil_AguaTanque`), calha em U com água rasa (filho `_Agua`, override de cena já aponta
para `Agua_Calha_Roda.mat`), torre + caixa d'água, bomba de éter com volante (filho `_Bomba`), sockets `Socket_Cascata_*` (boca da
calha) e `Socket_Bica_*` (saída da caixa d'água). Pedido do usuário: a água tem de vir de algum lugar, cair de verdade (nada de
"vidro"), a roda tem de mexer na água de um tanque (nada de "tapete azul sobre pedra"). Stylized Water 3 está em
`Assets/Addons/Stylized Water 3/`. Cena: `Assets/Scenes/Scene_World_02.unity`; casa intacta = `SM_Casa_Roda_Dagua` (raiz girada
270° em Y), ruína = `SM_Casa_Roda_Dagua_Destruida`.

## Fazer
1. **Textura/material**: `Materiais/Pedra_Tanque.png` com as mesmas opções de import de `Materiais/Vaso_Madeira.png` (Point, sRGB,
   mipmaps). Crie `Materiais/M_Vil_PedraTanque.mat` copiando `M_Vil_MadeiraVaso.mat` e trocando `_BaseMap`/`_MainTex` pela pedra.
2. **Remaps** (ModelImporter.AddRemap + SaveAndReimport) em `SM_Casa_Roda_Dagua.fbx` e `SM_Casa_Roda_Dagua_Destruida.fbx`:
   `M_Vil_PedraTanque` -> `M_Vil_PedraTanque.mat`; `M_Vil_AguaTanque` -> `Agua_Tanque_Roda.mat`. Não toque nos remaps existentes.
3. **Cena, casa intacta** (filhos novos sob a raiz `SM_Casa_Roda_Dagua`; nada de mexer no transform da raiz):
   a. Apague o GameObject `Agua do tanque` (era a água antiga; deixe o asset `SM_Agua_Tanque_Roda.asset` no disco).
   b. `Cascata da calha`: instância de `Prefabs/Waterfalls/Waterfall_5x20.prefab` (malha: boca em y=0, cai até y=-20, curva para
      +Z local até z≈5.1, 5 m de largura). Boca no `Socket_Cascata`, curvando para a FRENTE da casa (-Y do Blender = +Z local da
      raiz). Escala: largura = largura da água da calha / 5; altura = (altura da boca - topo da água do tanque + 0.1) / 20;
      profundidade escolhida para a lâmina andar ~1.1-1.3 m para a frente até a água. Prove por script: amostre os vértices da
      lâmina em mundo e verifique que nos 2/3 de cima ela passa entre r=1.70 e r=2.22 do eixo da roda (é onde as pás varrem) e que
      a base cai DENTRO do tanque (nem na parede nem fora). Desative os 2 sistemas de partículas filhos do prefab (escalam errado).
   c. Partículas (instâncias dos prefabs de `Prefabs/Particles/`, como filhos da raiz, NÃO da cascata escalada; ajuste tamanho/taxa
      para a escala de uma calha de 0.5 m, nada de explosão de 4 m):
      - `Respingo da queda` (`Waterfall Impact Splashes`) onde a lâmina toca a água do tanque.
      - `Névoa da queda` (`WaterfallMist`), discreta, no mesmo ponto.
      - `Respingo nas pás` (`Waterfall Impact Splashes`, menor) onde a lâmina encontra as primeiras pás, ~0.5 m abaixo da boca.
      - `Ondas do tanque` (`WaterRipples_Stationairy`) no ponto da queda e onde as pás saem da água do lado de trás (+Y do Blender).
      - `Gotas da roda`: sistema simples (material `Materials/Effects/SplashParticle.mat` ou o do `Waterfall Edge`), gotas pequenas
        (0.06-0.14) caindo com gravidade do lado de trás da roda, que sobe molhado, da altura do eixo até a água; mundo; ~25/s.
      - `Bica da caixa`: cascata fininha (mesmo prefab, escala pequena) do `Socket_Bica` até a água da calha + respingo pequeno.
   d. Roda: confirme que o `GiroContinuo` do `_Giratorio` continua lá e que o TOPO da roda anda para a frente (-Y do Blender, onde a
      água cai). Prove por script (gire 10° no eixo do componente e veja o deslocamento do ponto de cima). Se estiver ao contrário,
      inverta o sinal de `grausPorSegundo`. Mantenha 30°/s.
   e. Bomba: `GiroContinuo` em `SM_Casa_Roda_Dagua_Bomba` com `eixoLocal` = eixo do volante (direção de menor extensão da malha,
      no espaço local), 120°/s, `rajada` 0. Os filhos móveis NÃO podem ter Batching Static.
   f. Confira que o override de material do `_Agua` (Agua_Calha_Roda) continua valendo e que a água da calha corre PARA a boca.
      Se correr ao contrário, NÃO altere `Agua_Calha_Roda.mat` (a cidadela usa); relate.
4. **Ruína**: só confira que `_AguaTanque` recebeu o material pelo remap e que não sobrou override quebrado; nada de partículas.
5. Salve a cena (`EditorSceneManager.SaveScene`). Leia o console: zero erros novos.

## Files
`Materiais/Pedra_Tanque.png.meta`, `Materiais/M_Vil_PedraTanque.mat` (+ .meta), `SM_Casa_Roda_Dagua.fbx.meta`,
`SM_Casa_Roda_Dagua_Destruida.fbx.meta`, `Assets/Scenes/Scene_World_02.unity`. Nada mais (nada de scripts novos no projeto).

## Done when
Relatório curto: o que criou/apagou (nomes + posições locais/escalas), saída das provas de 3b e 3d, eixo/velocidade da bomba,
direção da água da calha, console. Capturas: crie uma câmera temporária com `renderPostProcessing`, renderize num RenderTexture
1280x720 e grave PNG em `UIReview/Visual/roda/depois_0..2.png` das mesmas posições usadas nas capturas "antes"
(`(13.0,2.4,25.5)->(12.8,2.4,15.0)`, `(5.5,3.0,23.0)->(12.5,2.2,15.5)`, `(20.5,3.5,23.5)->(13.0,2.0,16.0)`); antes de renderizar,
atribua por reflexão o campo `m_MainCamera` do `GrassComputeScript` à câmera e chame `Update`; restaure e destrua a câmera depois.
Para as partículas aparecerem, simule-as (`ParticleSystem.Simulate(2f, true, true)`) antes de renderizar.

## Dados do roda-01 (já gerado)
- `Socket_Cascata_01`: ponta da bica, Blender (WX=-4.8, y=-0.27, z=4.858); a água da calha desce 15° na bica até ali. Largura da
  água 0.48. Água do tanque em z=0.62 (local da raiz, Unity y=0.62); interior do tanque Blender x∈[-5.9,-4.0], y∈[-1.6,3.4].
- `Socket_Bica_01`: boca do cano da caixa d'água, Blender (-4.8, 4.12, 5.14); água da calha embaixo dela em z≈4.99.
- Roda: eixo Blender (WX, 0.9, 2.4), pás varrem r=1.70..2.22. Volante da bomba no filho `SM_Casa_Roda_Dagua_Bomba`.
- O editor pode estar em Play com o usuário testando: saia do Play antes de importar/mexer (é esperado).
