# Reformulação visual de BRASS SOULS

Implementada e verificada no Editor Unity 6000.0.70f1, na branch `feat/ui-game`, originada de `dev` (`825c3f7b`).

## Entrega

- Cena alterada: `Assets/Scenes/Scene_Main_Menu_01.unity`.
- Prefabs alterados: `Assets/Prefabs/World Managers/Player UI Manager.prefab` e `Assets/Prefabs/Save Slot (0).prefab`. Nenhum prefab novo foi necessário.
- `Scene_World_01` foi utilizada em Play Mode para verificar o HUD, sem alteração do arquivo da cena.
- Logo existente preservada: `Assets/Art/UI Sprites/BrrassSouls Logo2.png`. A composição altera escala, posição, tint e entrada, sem editar a imagem original.
- Tipografia da interface: TextMeshPro com a fonte LiberationSans já disponível. O lettering serifado do título continua na logo.
- Nenhum material, shader, sprite raster, fonte ou pacote externo novo. Molduras, marcas, símbolos e atmosfera são meshes de uGUI; os preenchimentos reutilizam Images existentes e materiais compartilhados.

## Linguagem visual

Carvão quase preto, latão escurecido, marfim e destaque âmbar. Botões usam texto e uma linha fina com um pequeno losango. Seleção leva cerca de 0,16 s; pressão responde durante 0,12 s, com movimento de poucos pixels. Estados desabilitados continuam legíveis.

A tela inicial tem entrada da logo em 1,2 s, instrução pulsante discreta e nenhuma placa cinza de botão. O menu preserva as opções reais, “Novo Jogo” e “Carregar Jogo”. Arquivo de personagens, retorno e diálogos compartilham cores e acabamentos; diálogos possuem fundo escurecido, bloqueio do mouse no fundo e navegação interna.

Vida usa vinho escuro em reservatório com extremidades chanfradas. A camada de dano aguarda 0,32 s e depois acompanha a vida; cura aparece imediatamente. HP crítico pulsa apenas o pequeno emblema. Stamina usa verde musgo, trilho mais fino e marcas inferiores: consumo imediato e interpolação apenas do preenchimento durante regeneração.

Canvas Scaler em 1920×1080, ajustado pela altura. Composição do menu centralizada e HUD ancorado no canto superior esquerdo. Larguras visuais fixas das barras substituem a opção antiga de aumentar a largura física conforme atributos, sem alterar máximos ou valores.

## Scripts

Todos os scripts novos estão em `Assets/UI/BrassSouls/`:

| Arquivo | Responsabilidade |
| --- | --- |
| `Scripts/BrassGraphic.cs` | Meshes de molduras, ornamentos, emblemas e atmosfera. |
| `Scripts/BrassFillShading.cs` | Sombreamento por vértice do preenchimento existente. |
| `Scripts/BrassStatPresentation.cs` | Observação dos Sliders, dano recente, pulso crítico e regeneração visual. |
| `Scripts/BrassHudVisibility.cs` | Ocultar HUD no título mantendo o manager persistente ativo. |
| `Scripts/BrassButtonVisual.cs` | Estados visuais de mouse, teclado e gamepad. |
| `Scripts/BrassTitlePresentation.cs` | Fades, pulso e adaptação de qualquer botão para os eventos existentes da tela inicial. |
| `Editor/BrassUIStyler.cs` | Aplicação explícita e repetível da skin pelo menu Tools → Brass Souls → UI. Não executa automaticamente ao importar nem no jogo. |

Nenhum script de gameplay, movimento, combate, salvamento ou Netcode foi alterado. `UI_StatBar`, `PlayerUIHudManager`, `PlayerUIPopUpManager`, `TittleScreenManager` e `UI_Character_Save_Slot` permanecem responsáveis pelo comportamento original. As quatro chamadas persistentes do botão inicial, inclusive inicialização do host, continuam configuradas.

A única correção fora da UI é `Assets/Addons/48 Particle Effect Pack/Script/csShowAllEffect.cs`: o tipo removido `GUIText` foi substituído por `UnityEngine.UI.Text`, com guarda de referência nula. O erro anterior impedia a compilação na Unity 6. Esse componente pertence à demonstração do addon.

## Verificação realizada

Testes manuais e automação pelo Unity MCP, em Play Mode:

- Entrada por tecla arbitrária, Space, clique fora da instrução e Start de gamepad virtual.
- Menu por mouse; navegação e confirmação por teclado; D-pad e botão South por dispositivo virtual do Input System.
- Estados normal, selecionado, pressionado e desabilitado; retorno do arquivo e composição dos diálogos.
- Transição por “Novo Jogo” e carregamento de um save real. O save carregou com HP 150/150 e stamina 100/100, reproduzidos pelos Sliders.
- Dano pelo `TakeDamageEffect` existente: HP 150 → 110; camada de dano permaneceu inicialmente cheia e depois convergiu para 110/150.
- Consumo pelo `TakeStaminaDamageEffect` existente: stamina 100 → 50; regeneração e preenchimento suave verificados.
- Cura pela alteração temporária do valor de rede em Play Mode, HP crítico, morte e `ReviveCharacter()`. Não foi testado um item consumível de cura.
- Resoluções reais de Game View: 1920×1080, 2560×1440, 3440×1440 e 1920×1200, cobrindo 16:9, ultrawide e 16:10.
- Auditoria final de 701 componentes entre os roots de UI/EventSystem e os dois prefabs: zero Missing Script e zero referência serializada quebrada detectada.
- Comparação dos eventos persistentes antes/depois: mesma quantidade, alvos e métodos. Nenhum objeto serializado original foi removido dos três arquivos de cena/prefab alterados.
- Console final sem erros. Os avisos preexistentes estão descritos abaixo.
- Geometria adicional das molduras e emblemas do HUD: 332 vértices. Nenhum material adicional fora dos materiais de texto. Não foi realizado profiling completo nem build standalone.

Houve capturas e revisão após a primeira implementação, segunda iteração e refinamentos posteriores. Foram corrigidos os CanvasRenderers das formas, a espessura/leitura da stamina, margens herdadas dos nomes de saves e apresentação dos diálogos. Capturas nativas do Game View ficam localmente em `UIReview/Captures/`, ignoradas pelo Git:

- `02-title-1920.png` e `02-menu-1920.png`: composição final de título e menu.
- `04-load-1920x1200.png` e `04-dialog-1920x1200.png`: arquivo e diálogo refinados.
- `04-hud-final-1920x1080.png` e `04-hud-3440x1440.png`: HUD refinado.
- `04-death-visible-1920x1080.png`: popup de morte com animação existente.

## Como revisar na Unity

1. Abra `Scene_Main_Menu_01` e entre em Play Mode.
2. Pressione uma tecla, clique ou use um botão do controle. Navegue entre as duas opções existentes.
3. Abra “Carregar Jogo”, confira nomes, tempos, seleção e retorno; carregue um save com atributos válidos para conferir os medidores.
4. No mundo, consuma stamina e receba dano. Observe leitura imediata, camada de dano e regeneração. Mudanças temporárias no Inspector durante Play Mode permitem conferir cura e HP crítico sem alterar assets.
5. Alterne as resoluções da Game View. Saia de Play Mode antes de editar assets.

A skin já está salva na cena e nos prefabs; não é necessário executar os comandos do Styler. Esses comandos reaplicam os valores de estilo e devem ser usados apenas quando essa reaplicação for desejada.

## Limitações e problemas anteriores

- O caminho existente de “Novo Jogo” cria `CharacterSaveData` sem inicializar vida, stamina, vitalidade e endurance; o teste entrou no mundo com medidores 0/0. Esse comportamento antecede a skin. A inicialização dos atributos não foi alterada, para preservar mecânicas e balanceamento. O carregamento de save com atributos válidos funciona.
- O Console apresenta aviso de tipos ausentes em `UniversalRenderPipelineGlobalSettings` e de `Skeleton_110` registrado como NetworkPrefab sem `NetworkObject`; esse prefab é ignorado pelo Netcode. Esses avisos não foram introduzidos pela UI.
- Inicialização do host e vínculos locais foram testados. Conexão entre duas instâncias e controle físico não foram testados; gamepad foi simulado pelo Input System.
- Nenhum save foi gravado ou excluído nos testes. Cura foi verificada pelo valor observado pela UI, sem exercitar uma mecânica de item.

Os próximos testes úteis são controle físico, cliente remoto e build na plataforma de destino. A inicialização de atributos de novo personagem e os avisos de URP/NetworkPrefab merecem correções próprias.

## Recuperação e segurança

Com autorização explícita, oito diretórios duplicados e não rastreados de `Assets/Addons` foram movidos para quarentena fora de Assets. Os 4.059 arquivos `.meta` rastreados que haviam sido reescritos por conflitos de GUID foram copiados antes da recuperação a partir da branch.

Backup e quarentena preservados em `UIReview/Recovery-20260925-220133/`; nenhum conteúdo foi apagado. `/UIReview/` foi adicionado ao `.gitignore` para manter backups e capturas fora dos commits. O stash anterior `antes de criar feat/ui-game` continua preservado e não foi reaplicado.
