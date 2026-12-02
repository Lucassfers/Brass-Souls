# Plano: construção da fase principal (mapa jogável)

Branch: `feat/fase-principal` (renomeada de `Feat/Blocking-System` em 2026-10-25, atualizada com `origin/dev`).

## Objetivo

Substituir o mapa de protótipo por uma fase simples e jogável, com:

1. Terreno com relevo, trilha e uma pequena floresta.
2. Uma ou duas casas (uma pronta e uma em ruínas).
3. Um acampamento com inimigos comuns.
4. A arena do Boss Orc, com parede de névoa.
5. Atmosfera (água, névoa, fogo, céu) e NavMesh refeito.

Nenhum pacote novo precisa ser instalado. Tudo abaixo já existe no projeto.

## Contexto levantado no projeto

| Item | Situação atual |
|------|----------------|
| Unity | 6000.0.70f1, URP |
| Cena do mundo | `Assets/Scenes/Scene_World_01.unity`, índice 1 na Build Settings |
| Carregamento | `WorldSaveGameManager.LoadWorldScene()` carrega `worldSceneIndex = 1` |
| NavMesh | `Assets/Scenes/Scene_World_01/NavMesh-Navmesh.asset` (precisa ser refeito) |
| Inimigos | `AICharacterSpawner` (prefab `Prefabs/Spawner/A.I Spawner`) instancia o inimigo no `Start` e chama `NetworkObject.Spawn()` |
| Boss | `AIBossCharacterManager` usa `bossID` e procura `FogWallInteractable` com `fogWallID` igual |
| Progresso do boss | Salvo em `bossesAwakened` / `bossesDefeated` por `bossID` |
| Posição do jogador | Salva em `CharacterSaveData` (`xPosition`, `yPosition`, `zPosition`) |

## Decisões

- **Construir dentro da `Scene_World_01`**, sem criar cena nova. Assim o índice 1, os
  managers, o boss e o carregamento continuam funcionando sem mexer em código.
- O conteúdo antigo de protótipo vai para um objeto desativado `_Prototipo_Antigo`
  e só é apagado no fim, depois de testar.
- Organizar a hierarquia em grupos raiz: `--- AMBIENTE ---`, `--- CASAS ---`,
  `--- INIMIGOS ---`, `--- BOSS ---`, `--- ATMOSFERA ---`, `--- GAMEPLAY ---`.
- Objetos de cenário estáticos marcados como **Static** (Navigation e Batching).
- **A cena é um arquivo grande e difícil de mesclar.** Combinar com o time que ninguém
  edita a `Scene_World_01` enquanto esta branch estiver aberta.

## Assets que serão usados

| Uso | Asset | Caminho |
|-----|-------|---------|
| Vegetação, rochas, relevo, trilha, céu | Synty POLYGON Generic | `Assets/Synty/PolygonGeneric/Prefabs` |
| Casas modulares / ruínas | Kit `SM_Bld_Base_*` (Synty) | `Assets/Synty/PolygonGeneric` |
| Casa pronta | Low Poly Bakers House (`Baker_house`) | `Assets/Addons/LowpolyBakersHouse` |
| Acampamento orc | PolyNext (`Gold_Mine`, `Trolley`, `Tree1-3`, `Stone1-5`) | `Assets/PolyNext/Low Poly Orc Warrior/Environment/Prefabs` |
| Água e cachoeira | Stylized Water 3 | `Assets/Addons/Stylized Water 3` |
| Grama interativa | GrassTool MinionsART | `Assets/Tools/GrassTool MinionsART` |
| Névoa | Fog Particles (`Whitish Fog`) | `Assets/Addons/Fog Particles` |
| Fogueiras | Low Poly Fire Particles (`Yellow-FireWood`) | `Assets/Addons/Low Poly Fire Particles` |
| Efeitos extras | SimpleFX | `Assets/Addons/SimpleFX` |
| Blockout | Invector LITE / `Prototype_Material_01-03` | `Assets/Addons/Invector-3rdPersonController_LITE`, `Assets/Art/Materials` |
| Inimigos e boss | `Enemy`, `Orc_Warrior_Boss`, `A.I Spawner`, `Fog Wall Interactable` | `Assets/Prefabs` |

## Layout proposto

```
   [Montanhas / Background_Mountain ao fundo]
   ┌───────────────────────────────────────────┐
   │  ARENA DO BOSS  ◄── Fog Wall               │
   │      (névoa)        │                      │
   │                     │ trilha               │
   │   ACAMPAMENTO ORC ──┘                      │
   │  (Gold_Mine, fogueira, 2-3 spawners)       │
   │          │                                 │
   │   rio ~~~│~~~ ponte / vau                  │
   │          │                                 │
   │  FLORESTA (pinheiros, árvores mortas)      │
   │          │                                 │
   │  VILA: Baker_house + casa em ruínas        │
   │          │                                 │
   │      [SPAWN DO JOGADOR]                    │
   └───────────────────────────────────────────┘
   [Cliffs nas bordas = limite do mapa]
```

A progressão é linear e fácil de ler: vila (segura), floresta, rio, acampamento
(combate) e boss.

## Etapas

### Fase 1: blockout (tamanho e fluxo)

1. Mover o conteúdo atual para `_Prototipo_Antigo` e desativar.
2. Criar um Unity Terrain (por exemplo 200 x 200) ou chão com `Ground_Grass_Large`.
3. Montar as áreas com blocos cinza do Invector e os materiais de protótipo.
4. Posicionar o ponto de spawn do jogador na vila.
5. Testar: atravessar o mapa a pé, medir o tempo até o boss (meta: 2 a 4 minutos)
   e conferir se a câmera não atravessa paredes.

### Fase 2: terreno e limites

1. Esculpir colinas e o leito do rio no Terrain e pintar texturas de grama e terra.
2. Fechar as bordas com `Cliff_01-04`, `Hill_01-05` e rochas. Não pode haver
   buracos por onde o jogador caia para fora do mapa.
3. Colocar `Mountain` / `Background_Mountain` e `Skydome_01` ao fundo.
4. Fazer a trilha com `Road_Gravel_*` ligando vila, acampamento e arena.

### Fase 3: vegetação

1. Floresta com `Tree_Pine`, `Tree_Dead`, `Bush`, `Shrub`, `Fern`, `Log` e `Stump`.
2. Rochas `Rock_01-10` e `Rock_Pebbles` para quebrar a repetição.
3. Grama com o pincel da GrassTool, concentrada nas áreas onde o jogador anda.
4. Árvores mortas e menos verde perto do acampamento e da arena, para dar clima souls.

### Fase 4: casas

1. `Baker_house` na vila.
2. Uma casa em ruínas com o kit `SM_Bld_Base_*` (`Wall_Destroyed`, pilares, telhado quebrado).
3. Barris e caixotes em volta.
4. Conferir os colliders (usar os `*_Collision` do Synty onde houver).

### Fase 5: acampamento de inimigos

1. `Gold_Mine` como ponto central, `Trolley`/`Trolley_Gold`, fogueira `Yellow-FireWood`.
2. 2 ou 3 `A.I Spawner` com o prefab `Enemy`, espaçados para o jogador lutar contra
   um ou dois de cada vez.
3. Testar o aggro: os inimigos não podem acordar todos de uma vez ao chegar na vila.

### Fase 6: arena do boss

1. Área aberta e plana, sem obstáculos que prendam o boss ou a câmera.
2. `Fog Wall Interactable` na entrada com `fogWallID` igual ao `bossID` do `Orc_Warrior_Boss`.
3. Névoa com `Whitish Fog` e iluminação mais fechada.
4. Reaproveitar o trigger e a intro do boss que já existem na cena atual (mover, não recriar).

### Fase 7: água e atmosfera

1. Rio com Stylized Water 3 (material River) e uma cachoeira (`Waterfall_5x20`).
2. Ponte ou vau para atravessar. A água não deve ter collider que bloqueie o jogador.
3. Configurar o *Set up render feature* do Stylized Water 3 no URP Renderer, se a
   água aparecer sem efeitos. **Isso altera um asset de configuração do projeto,
   então só será feito com sua autorização.**
4. Ajustar a luz direcional, o fog da cena e o skybox.

### Fase 8: NavMesh, desempenho e limpeza

1. Marcar todo o cenário como Static, refazer o NavMesh e conferir se os inimigos
   alcançam o jogador e não atravessam casas.
2. Medir o FPS com o painel F3 (`PerformanceOverlay`) e aplicar *occlusion culling*
   e LOD se cair abaixo de 55.
3. Apagar o `_Prototipo_Antigo`.

## Riscos

| Risco | Como evitar |
|-------|-------------|
| Saves antigos guardam a posição do jogador do mapa velho, que pode ficar dentro de uma rocha ou no ar | Testar com personagem novo. Se necessário, ajustar a posição inicial em uma tarefa separada |
| Conflito na `Scene_World_01` com outra branch | Combinar com o time, fazer commits pequenos por fase |
| Boss ou inimigos sem NavMesh após mudar o mapa | Refazer o NavMesh ao final de cada fase que mexer no relevo |
| Queda de FPS com grama e água | Medir com o F3 a cada fase |
| Multiplayer: objetos de cenário com `NetworkObject` | Cenário fica sem `NetworkObject`. Só spawners e inimigos usam Netcode |

## Como testar na Unity

1. Abrir pela `Scene_Main_Menu_01`, criar um personagem novo e entrar no mundo.
2. Atravessar o mapa da vila até o boss, sem cair para fora e sem travar em colisões.
3. Lutar no acampamento: os inimigos devem spawnar, perseguir e atacar.
4. Entrar na arena: a parede de névoa fecha, a intro toca e as duas fases do boss funcionam.
5. Sair e carregar o jogo: o jogador volta na posição salva.
6. Testar com host e cliente (ParrelSync) para conferir o spawn dos inimigos na rede.
7. Conferir FPS com F3.

## Pacotes opcionais (não instalados, só com autorização)

- `com.unity.probuilder` (ProBuilder): pontes, plataformas e paredes sob medida.
- `com.unity.terrain-tools` (Terrain Tools): pincéis de erosão e ruído.
- `com.unity.polybrush` (Polybrush): pintar props sobre meshes.

Nenhum deles é necessário para esta fase.
