# HUD de Brass Souls

## Ajustar o visual

O prefab principal continua em `Assets/Prefabs/World Managers/Player UI Manager.prefab`.
O slot reutilizável está em `Assets/Prefabs/UI/Quick Slot UI.prefab`.

As cores do título, da tela de saves e da morte vêm da paleta ativa (`BrassHudTheme.palette`);
veja `design.md` na raiz do projeto e **Tools > Brass Souls > UI > Apply palette to all screens**.
Edite `BrassHudTheme.asset` para ajustar latão, vida, stamina, fonte, margens,
larguras das barras, escala dos equipamentos e tempos da morte. `equipmentOffset`
desloca apenas os slots; `equipmentSlotSize` define seu tamanho (84 × 112).
`slotFrameTint` mantém a mesma cor da moldura em todas as mãos e estados. Depois execute
**Tools > Brass Souls > UI > Apply refined HUD** e salve a cena aberta.
O comando atualiza o prefab e as instâncias abertas; pode ser repetido sem duplicar elementos.
O comando antigo **Apply HUD skin** encaminha para a mesma implementação.

As molduras, selos, ícones de itens e elementos de morte são sprites PNG em
`../Sprites/HUD` e `../Sprites/Death`, vinculados pelo catálogo `BrassHudSprites.asset`.
Os ornamentos principais foram gerados com a ferramenta image_gen; os prompts estão
em `../Sprites/GENERATION.md`. As barras de status usam também preenchimento texturizado
gerado por IA. Fundo dos slots, vinheta e filete são gradientes auxiliares simples, gravados como PNG durante a importação.
O código de gameplay não gera nem lê pixels. Os desenhadores antigos da HUD
foram removidos depois de substituir seus componentes por sprites.

Para trocar a arte, substitua o PNG correspondente e execute **Import HUD sprite artwork**,
depois **Apply refined HUD**. O importador usa alpha real, Full Rect, pivô central,
Bilinear, Clamp, sem mipmaps e sem compressão. Preserva os PNGs originais e os IDs
dos subassets ao refazer o recorte. Não sobrescreve gradientes já existentes.

## Responsabilidades

- `PlayerUIHudManager`: mantém os métodos usados pelos callbacks existentes do Netcode.
- `BrassStatPresentation`: observa os Sliders; mantém o rastro de dano e suaviza consumo/recuperação de recursos.
- `BrassBarLayout`: expande a barra conforme o máximo e limita sua largura à área útil.
- `BrassHudSprites`: catálogo dos sprites e limites visíveis dos ícones, calculados no Editor.
- `BrassHudSpriteAssets`: importação, recortes e análise de margens transparentes.
- `BrassQuickSlotView`: ícone equipado, estado vazio, selecionado e foco. Não equipa itens.
- `BrassHudPlayerBinding`: sincroniza os valores iniciais e a mão usada do jogador local;
  remove suas inscrições ao desligar e esconde a morte ao reviver.
- `BrassDeathPresentation`: uma única sequência em tempo real, independente de `Time.timeScale`.
  Reinicia com `Show()`, encerra com `Hide()` e também fecha na troca de cena.
- `BrassHudSafeArea`: ancora a HUD na área segura; a morte continua cobrindo a tela inteira.

O `PlayerUIPopUpManager.SendYouDiedPopUp()` continua sendo o ponto de entrada da morte.
O texto existente **VOCÊ MORREU** foi preservado. Para personalizá-lo, edite o TMP
`You Died Pop Up Text`; o eco acompanha esse texto automaticamente.

A morte segue o estilo de Elden Ring: o mundo continua visível e só uma faixa preta suave
(`Sprites/Death/band.png`, gradiente gerado na importação) cruza a tela atrás do texto.
O texto da frente fica parado; o eco (`You Died Background Text`) começa sobreposto a ele,
com opacidade baixa, e vai abrindo (espaçamento + escala) durante toda a sequência.
No tema: `deathDarkness` (opacidade da faixa), `deathBandHeight`, `deathTitleSpacing`,
`deathEchoSpacing`, `deathEchoScale` e `deathEchoOpacity`. A cor vem de `death` na paleta ativa.
Para reaplicar só a morte, use **Tools > Brass Souls > UI > Apply death screen**.

## Slots

Os callbacks `SetRightWeaponQuickSlotIcon` e `SetLeftWeaponQuickSlotIcon` continuam
recebendo os IDs do banco de itens. Slots vazios ficam sem imagens internas;
um item sem sprite também não recebe ícone genérico. Os números indicam a posição no array de equipamentos.
Se o banco do menu já tiver sido destruído na troca de cena, a HUD consulta o item
equipado no inventário do jogador local. Não depende de um singleton destruído.

A moldura usa duas Images com a mesma metade do sprite; a direita é espelhada.
Isso garante simetria exata, mesmo se a imagem gerada tiver pequenas diferenças.
O sprite ativo é `slot-frame-simple.png`, com bordas finas e pequenos detalhes nos cantos.
O antigo `slot-frame.png` e os objetos de sigilos vazios foram preservados como contexto,
mas não aparecem na HUD. Todas as categorias usam o mesmo padding de 12 unidades. Os ícones são ajustados
pelos limites dos pixels visíveis, mantendo o centro no centro da área de conteúdo.
O catálogo inclui os ícones dos assets `Item` em `Assets/Data`; após adicionar um
novo item, reimporte a arte para registrar suas margens transparentes. Um sprite
externo ao catálogo continua funcionando com alinhamento pelo seu retângulo completo.

A espada existente usa agora o sprite novo `sword-sigil.png`; seu ID, modelo,
ações e estatísticas continuam no mesmo asset `Straight Sword.asset`. As legendas
compartilham um material TMP com contorno escuro. A seleção acrescenta apenas um
pequeno filete discreto abaixo da legenda. A moldura sobreposta clara foi desativada.

### Revisão dos slots retangulares

Os quatro slots usam 84 × 112, com margem horizontal de 96 unidades na resolução
de referência. `equipmentOffset.x = 48` acrescenta esse afastamento à margem geral.
Legendas de 16 unidades, em negrito e com contorno escuro, preservam a leitura sobre
o cenário. Os estados vazio, equipado, seleção entre mãos e atualização de magia/item
foram conferidos em Play Mode. Capturas desta revisão: `UIReview/rectangular-slots/`.

Arquivos desta revisão: `BrassHudTheme.cs`, `BrassQuickSlotView.cs`,
`BrassHudSkinBuilder.cs`, `BrassHudSpriteAssets.cs`, `BrassHudValidation.cs`,
tema/catálogo, material `Cinzel HUD Labels`, sprite `slot-frame-simple.png` com seu
`.meta`, prefabs `Player UI Manager` e `Quick Slot UI`, overrides de
`Scene_Main_Menu_01`, este README e `Sprites/GENERATION.md`.

## Barras expansíveis

As molduras usam duas Images em modo Sliced com a mesma metade do sprite; a direita
é espelhada. O border do 9-slice mantém as terminações com tamanho fixo e estende
apenas os trilhos retos. Fundo, preenchimento e rastro de dano continuam separados
e vinculados ao Slider existente. O padding interno é medido na arte durante a importação.

### HUD de status compacto

Vida tem 18 unidades de altura; Stamina, 14; o intervalo é 5. As larguras de referência
são 460 e 368, respectivamente, em um Canvas de 1920 × 1080. O símbolo junto à Vida mede
28 unidades de altura e usa duas metades espelhadas, com proporção preservada.
`statFrameTint`, `healthHeight`, `staminaHeight`, `statBarGap`, `statBarOffsetX` e
`statMedallionSize` permitem ajustar somente esse conjunto no tema.

Sprites ativos: `status-frame-minimal.png`, `status-medallion.png` e `status-fill.png`.
As extremidades da moldura são planas, com cantos discretamente chanfrados e filetes finos.
O 9-slice mantém apenas cerca de 4 unidades fixas nas extremidades da Vida e 3 na Stamina.
As molduras anteriores permanecem como contexto e não são usadas nessas barras.
Para reaplicar apenas status, use **Tools > Brass Souls > UI > Apply refined stat bars**.
O comando importa esses três sprites, atualiza o prefab e alinha os overrides de
posição nas cenas abertas. Salve a cena após usar o comando. Slots e morte permanecem intactos.

Em `BrassStatPresentation`, `damageHold` controla o atraso do rastro de dano (0,32 s)
e `damageCatchUp` controla sua velocidade. `consumptionResponse` e `recoveryResponse`
controlam a suavização visual da Stamina. Vida principal e cura são imediatas;
nenhuma animação escreve nos valores do Slider ou nos atributos do jogador.
O medalhão não pulsa nem ganha brilho quando um recurso está cheio.

`Mana Bar` fica abaixo da Stamina e desativada por padrão. O tema já expõe largura,
altura, cor e crescimento específicos. O binding futuro pode ser feito ainda com a barra oculta:

```csharp
hud.SetMaxManaValue(maxMana);
hud.SetNewManaValue(0, currentMana);
hud.SetManaBarVisible(true);
```

Esses métodos atualizam apenas a apresentação; nenhum atributo, evento de rede ou
sistema de Mana foi criado. `SetManaBarVisible(false)` volta a ocultar a terceira barra.

Arquivos dessa revisão: `BrassHudTheme.cs`, `BrassHudSprites.cs`, `BrassBarLayout.cs`,
`BrassStatPresentation.cs`, `BrassHudSkinBuilder.cs`, `BrassHudSpriteAssets.cs`,
`BrassHudValidation.cs`, `PlayerUIHudManager.cs`, tema/catálogo, os três sprites
`status-*.png` e seus `.meta`, prefab `Player UI Manager`, overrides de status de
`Scene_Main_Menu_01`, este README e `Sprites/GENERATION.md`.
Prévia e auditoria: `UIReview/status-hud-20261005/` (ignorado pelo Git).

A revisão minimalista altera `BrassHudTheme.cs`, `BrassHudSkinBuilder.cs`,
`BrassHudSpriteAssets.cs`, tema/catálogo, prefab `Player UI Manager`, três overrides
de posição em `Scene_Main_Menu_01`, `status-frame-minimal.png` com seu `.meta`
e a documentação. Capturas e auditoria dessa revisão ficam em `UIReview/minimal-bars-20261005/`.

No tema, `healthReferenceMax` e `staminaReferenceMax` definem o máximo de referência;
`healthWidth` e `staminaWidth` definem a largura nessa referência. A diferença entre
o máximo atual e essa referência é multiplicada por `healthGrowthPerPoint` ou
`staminaGrowthPerPoint`; o crescimento funciona também abaixo da referência.
`minimumBarWidth`, `maximumBarWidth` e a área segura limitam o tamanho. Ajustar o layout não altera
o valor ou máximo do Slider, nem as estatísticas de rede.

O projeto possui um slot de magia, mas ainda não possui inventário/casting de spells.
A apresentação está pronta para integração por:

```csharp
hud.SetSpellQuickSlotIcon(index, sprite);  // null limpa o slot
hud.SetSelectedSpellSlot(index);          // -1 remove a seleção
hud.SetItemQuickSlotIcon(sprite);
```

Para adicionar magias, duplique o slot e vincule os componentes no array `spellSlots`
do HUD Manager. Ajuste o layout correspondente no builder antes de reaplicar a skin.
O foco é exposto por `SetFocused(bool)` e eventos de ponteiro/seleção para reutilização
em menus. Na HUD de gameplay, todos os gráficos são passivos e não capturam cliques.

## Barra do boss

É o prefab `Assets/Prefabs/UI/Boss Health Bar.prefab`, instanciado em
`HUD Manager/Boss Health Bars Parent`, e segue a mesma linguagem das barras
do jogador: moldura `status-frame-minimal` espelhada e fatiada, preenchimento `status-fill`
e rastro de dano (`BS Recent Damage`) animado por `BrassStatPresentation`. Diferenças:

- Vermelho mais profundo (`0.60, 0.10, 0.09`), para não confundir com a Vida do jogador.
- Remates em losango (`BS Finials`, sprite `Sprites/HUD/boss-finial.png`), desenhado por código
  com a mesma luz de cima à esquerda da logo. As barras do jogador continuam com pontas planas.
- Nome em Cinzel 24, marfim, alinhado à esquerda sobre a barra, com o material `Cinzel HUD Boss Name`.
  É uma cópia de `Cinzel HUD Labels` com contorno e sombra multiplicados por 16/24: no TMP essas
  larguras crescem com o tamanho da fonte, e assim o nome fica com o mesmo traço das legendas (16).
  Se mudar o material das legendas, refaça essa proporção.
  `UI_Boss_HP_Bar` escreve o nome no primeiro `TextMeshProUGUI` filho de `Health Bar`,
  então `Boss Name` deve continuar sendo o único texto ali.
- `scaleBarLengthWithStats` fica desligado: a largura não depende da vida do boss.
- `Boss Health Bars Parent` ocupa a altura da área segura com 430 unidades de margem lateral, para nunca
  encostar nos slots. A `LayoutElement` da barra limita a largura entre 560 e 1048 unidades:
  1000 de barra em 16:9 e 21:9, cerca de 755 em 4:3. Várias barras empilham com intervalo de 10.

O material `Cinzel HUD Labels` ganhou uma sombra suave (underlay) além do contorno. Ela vale para
o nome do boss e para as legendas dos slots, que antes sumiam sobre cenários claros.

O builder (**Apply refined HUD**) não recria nem altera essa barra; ajuste-a direto no prefab.
Capturas: `UIReview/boss-bar-20261024/` (ignorado pelo Git).

## Barra flutuante dos personagens

É o prefab `Assets/Prefabs/UI/Character/Character HP Bar.prefab`, dentro de `Character UI` (Canvas em
World Space) nos prefabs `Enemy`, `Player` e `Orc_Warrior_Boss`. Usa a mesma linguagem da barra do boss:

- Moldura `status-frame-minimal` espelhada e fatiada, tinta `statFrameTint`; fundo, preenchimento e
  rastro de dano com `status-fill`, nas cores da barra do boss (vermelho `0.60, 0.10, 0.09`).
- Tamanho 100 × 6 em unidades da barra (1 unidade = 1 cm no mundo: escala 0,1 no Canvas e 0,1 na barra).
  O multiplicador do 9-slice é `61 / 6` e o recuo interno vem de `statFillInsets`.
- Nome e dano em Cinzel com o material `Cinzel HUD Labels`, cor `ivory`, alinhados à esquerda: o dano
  (11 / 1) fica logo acima da barra e o nome (8 / 2, largura da barra, com reticências) uma linha acima
  do dano. O nome fica desligado e só aparece quando `displayCharacterNameOnDamage` está ativo.
- `BrassStatPresentation` anima o rastro de dano. Quando a barra está escondida, `UI_Character_HP_Bar`
  a reativa na vida anterior antes de aplicar a nova, para o rastro aparecer já no primeiro golpe.

O builder também não altera essa barra; ajuste-a direto no prefab.

## Verificar na Unity

1. Execute **Tools > Brass Souls > UI > Validate refined HUD** para checar referências,
   renderização dos ornamentos, estados vazios, fonte e etapas da animação.
2. Entre no jogo pelo fluxo habitual. Confira vida, stamina, dano, cura e regeneração.
3. Troque as armas de ambas as mãos; confira ícones, mão em uso e estado desarmado.
4. Morra e reviva; repita a morte durante a transição. Ela deve reiniciar sem flashes.
5. Confira a Game View em 1280×720, 1920×1080, 1440×1080 e 2560×1080.
6. Em host e cliente, confirme que ações do outro jogador não alteram sua HUD.

As capturas e os resultados da migração para sprites ficam em `UIReview/sprite-hud/`
(ignorado pelo Git). A validação verifica referências, Images com sprites, molduras
espelhadas, centralização, estados dos slots, crescimento das barras com pontas
fixas, valores do Slider e a animação da morte. Multiplayer com dois clientes
precisa ser conferido pelo fluxo habitual do projeto.

Verificação da migração para sprites: Unity 6000.0.70f1 sem erros de C#, 49 Images com sprites,
ícones de armas por callback e magia/item pelas APIs,
estados equipado/desarmado, barras expandidas, animação de morte com tempo pausado,
morte por vida zero e cancelamento ao reviver. Capturas em 1280×720, 1920×1080,
1440×1080 e 2560×1080. O teste de host usou um gerenciador de sessão temporário
e porta 17879 em memória quando necessário; não escreveu saves.

Arquivos da migração: `BrassHudSkinBuilder.cs`, `BrassHudSpriteAssets.cs`,
`BrassHudValidation.cs`, `BrassHudSprites.cs`, `BrassBarLayout.cs`, `BrassHudTheme.cs`,
`BrassQuickSlotView.cs`, `BrassDeathPresentation.cs`, catálogo/tema, material de legendas, 13 PNGs e respectivos
`.meta`. Também foram atualizados os prefabs `Player UI Manager` e `Quick Slot UI`,
os overrides da HUD em `Scene_Main_Menu_01` e apenas o `itemIcon` de `Straight Sword`.

## Limpeza do desenho antigo em C#

Foram removidos `BrassHudGraphic.cs`, `BrassFillShading.cs` e seus `.meta`, após
eliminar todas as referências em cenas e prefabs. O prefab da HUD e a cena
`Scene_Main_Menu_01` perderam sete objetos decorativos desativados: duas molduras,
dois símbolos laterais, dois brilhos de preenchimento e a conexão antiga dos slots.
Os dois componentes de sombreamento removidos estavam desativados nas Images de fill.

`BrassUIStyler` mantém o menu e o atalho para aplicar a HUD atual; os métodos antigos
`StyleHud` e `StyleBar` foram eliminados. `BrassGraphic` mantém somente os desenhos
usados pelo título e pelos menus de saves, com os IDs serializados preservados
(`Rule = 2`, `Atmosphere = 5`, `Panel = 6`). Os desenhos antigos das barras e símbolos
e o helper `Ring` foram removidos.

`BrassHudSkinBuilder` e `BrassHudValidation` usam somente os tipos atuais. Lógica de
stats, slots, morte, visibilidade, área segura e binding do jogador permanecem.
Os sprites atuais e as rotinas de importação também permanecem.

A comparação de 206 referências funcionais e eventos de botões antes/depois
ficou idêntica. A auditoria está em `UIReview/procedural-cleanup/`, ignorado pelo Git.
A HUD tem 99 objetos após a limpeza; reaplicar a skin não recria o desenho antigo.
Validação de prefab e compilação passaram sem Missing Scripts. Em Play Mode foram
conferidos a visibilidade no título/mundo, callbacks de vida/stamina, atualização
de ícones e morte com tempo pausado, incluindo seu encerramento automático.
Ao sair do teste houve um erro de `ShaderInteractor` em `GrassComputeScript.cs:475`,
no sistema de grama. Esse sistema não foi alterado nesta limpeza de UI.

Nenhum pacote adicional é necessário. A fonte Cinzel Regular de Natanael Gama é
distribuída com a licença SIL OFL em `../Fonts/OFL.txt`.
Fonte oficial: https://github.com/NDISCOVER/Cinzel
