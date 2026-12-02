Goal: tela cheia "COMO JOGAR" no estilo dos menus de tutorial da Ubisoft (abas de seção no topo, 3 cards com imagem por página, avançar clicando), dentro da paleta de latão do Brass Souls. Aparece no início da demo (primeira vez) e pode ser reaberta pelo menu de pausa.

AUTORIZADO pelo usuário: trabalhe na branch atual (feat/renascimento-na-caldeira). As demais alterações locais são do usuário: não toque nelas, sem git add/commit/stash/restore.

Files (só estes):
- Assets/Scripts/UI/ComoJogar.cs (NOVO)
- Assets/Scripts/UI/MenuDoJogo.cs (alteração pequena)
- Assets/Scripts/Story/StoryDirector.cs (alteração pequena)
Não mexa em cena, prefab, .meta, StoryUI.cs ou outro arquivo. Não abra nem use o Editor da Unity.

== ComoJogar.cs ==
Siga o padrão do MenuDoJogo.cs (leia-o inteiro antes): MonoBehaviour persistente criado por [RuntimeInitializeOnLoadMethod(BeforeSceneLoad)] + DontDestroyOnLoad, UI montada por código, fonte/paleta de Resources.Load<EstiloDosMenus>(EstiloDosMenus.CaminhoResources), cores com fallback como no MenuDoJogo, BrassGraphic (namespace BrassSouls.UI; shapes: Rule, Atmosphere, Panel, Ornament, Diamond, Fade, Glow, Band) para molduras/ornamentos. Canvas ScreenSpaceOverlay, sortingOrder 96 (acima do MenuDoJogo, 95), CanvasScaler 1920x1080 match .5, GraphicRaycaster.

API pública:
  public static bool Aberto { get; }
  public static void Abrir(System.Action aoFechar = null)   // se já aberto, ignora
Ao abrir: igual ao Pausar() do MenuDoJogo: guarda o timeScale anterior e usa Time.timeScale = 0; PlayerInputManager.instance.enabled = false se existir. NÃO pausa AudioListener (música continua). Ao fechar: restaura o timeScale anterior; reabilita PlayerInputManager só se !MenuDoJogo.Aberto e se estiver numa cena de mundo (WorldSaveGameManager.instance.IsWorldScene(SceneManager.GetActiveScene().buildIndex)); depois invoca aoFechar. Tudo com Time.unscaledDeltaTime. Fechar sozinho ao trocar de cena.

Layout (referência 1920x1080):
- Fundo: Image preta tela cheia (alpha .92, bloqueia cliques) + BrassGraphic Atmosphere por cima (halo central suave) para dar profundidade.
- Topo: "COMO JOGAR" pequeno (cor metal, characterSpacing 12, ~22pt) com Ornament embaixo. Abaixo, fileira de ABAS com os nomes das páginas (MOVIMENTO, COMBATE, DEFESA, ESQUIVA, MUNDO) separadas por Diamond pequeno: aba ativa cor highlight; inativas textMuted; uma Rule de metal sublinha a aba ativa e DESLIZA (lerp .25 s) até ela ao trocar; abas clicáveis (Button) com hover clareando.
- Centro: 3 cards lado a lado (~500 x 600 cada, espaço 40). Cada card:
  * fundo BrassGraphic Panel (cor surface/raised) com moldura fina de metal;
  * imagem no topo (500x312, Image, cor branca) com Resources.Load<Sprite>("UI/ComoJogar/" + id). Se o sprite não existir: retângulo raised com o título apagado no meio (placeholder), nunca erro;
  * gradiente escuro na base da imagem (BrassGraphic Fade ou equivalente) para fundir com o card;
  * número pequeno "01" "02" "03" no canto superior esquerdo da imagem (metal);
  * título (highlight, ~30pt, maiúsculas, characterSpacing 4);
  * fileira de TECLAS: cada tecla é uma keycap desenhada (BrassGraphic Panel com borda metal + TMP no meio, largura automática pelo texto, altura 44); texto solto entre teclas em textMuted pequeno. Formato da string: tokens separados por espaço; [X] (pode ter espaço dentro dos colchetes, ex. [Clique esq.]) vira keycap, o resto vira texto solto. Ex.: "[W] [A] [S] [D]", "[Shift] + [Clique esq.]", "segurar [Clique dir.]".
  * descrição (text, ~22pt, alinhada à esquerda, 2-4 linhas).
  * hover do mouse: card sobe 6 px e a moldura acende (highlight), .15 s.
- Base: à esquerda "2 / 5" + Diamonds por página (ativo aceso); à direita prompts com keycaps: "[A] Anterior", "[D] Próximo" (na última página vira "[Enter] Começar"), "[Esc] Fechar"; os prompts também são clicáveis. Setas grandes (◀ ▶ em TMP) clicáveis nas laterais da fileira de cards (escondidas na primeira/última página).
- Animação: abrir = fade .4 s + conteúdo sobe 20 px; trocar página = os 3 cards saem para o lado oposto ao avanço (.18 s) e os novos entram escalonados (atraso .07 s entre cards, slide 60 px + fade, EaseOutCubic). Fechar = fade .3 s.
- Entrada: D, Seta direita, Enter, Espaço, gamepad A/direcional direita = próximo (na última página fecha). A, Seta esquerda, gamepad direcional esquerda = anterior. Esc, Backspace, gamepad B/Start = fechar. Ignorar entrada nos primeiros .35 s após abrir. Teclas 1-5 vão direto para a página. Som: AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Navegar) ao trocar página, .Confirmar ao começar, .Voltar ao fechar por Esc, .AbrirMenu ao abrir.

Conteúdo (pt-BR, acentos corretos). id da imagem | título | teclas | descrição:
MOVIMENTO
- mov_andar | Andar | [W] [A] [S] [D] | Mova-se pelo mundo. O personagem segue a direção da câmera.
- mov_camera | Câmera | [Mouse] | Mova o mouse para olhar ao redor e enxergar o perigo antes que ele te enxergue.
- mov_correr | Correr | segurar [Shift] | Corra enquanto segura Shift. Correr consome stamina — fique de olho na barra.
COMBATE
- com_leve | Ataque leve | [Clique esq.] | Golpes rápidos. Clique de novo no tempo certo para encadear um combo.
- com_pesado | Ataque pesado | [Shift] + [Clique esq.] | Golpe lento e devastador. Segure para carregar e quebrar a postura do inimigo.
- com_travar | Travar alvo | [Roda do mouse] | Clique a roda para travar a câmera no inimigo. Mova o mouse para trocar de alvo.
DEFESA
- def_guarda | Guarda | segurar [Clique dir.] | Erga o escudo para absorver golpes. Cada bloqueio gasta stamina; sem ela, sua guarda quebra.
- def_aparar | Aparar | tocar [Clique dir.] | Toque no instante exato do golpe para desviá-lo e deixar o inimigo vulnerável.
- def_critico | Golpe crítico | [Clique esq.] | Com o inimigo atordoado à sua frente, ataque para desferir um golpe crítico devastador.
ESQUIVA
- esq_rolar | Rolamento | [Espaço] + direção | Role para atravessar ataques sem ser atingido. Também quebra barris e caixas.
- esq_backstep | Passo atrás | [Espaço] parado | Sem se mover, dê um salto rápido para trás e saia do alcance.
- esq_contra | Ataque na esquiva | [Espaço] + [Clique esq.] | Ataque logo após rolar ou recuar para punir o inimigo na hora.
MUNDO
- mun_interagir | Interagir | [E] | Aproxime-se de portões, objetos e anotações e aperte E para interagir.
- mun_caldeira | Caldeira da Ordem | [E] | Acenda as caldeiras para restaurar a Ordem. Descanse nelas para recuperar a vida — é ali que você renasce.
- mun_nevoa | Névoa | [E] | Uma parede de névoa guarda a arena do chefe. Atravesse-a só quando estiver pronto.

Deixe o conteúdo num array estático legível no topo do arquivo (struct Pagina { titulo; Card[] cards }, struct Card { id, titulo, teclas, descricao }).

== MenuDoJogo.cs ==
1. Pausa: adicionar Botao(coluna, "Como jogar", ...) entre "Continuar" e "Configurações". Ao clicar: esconder o painel de pausa e chamar ComoJogar.Abrir(() => mostrar o painel de pausa de novo, selecionando esse botão). Manter Encadear e botaoConfigDaPausa apontando para o botão de Configurações.
2. Update: se ComoJogar.Aberto, return no início (o Esc é do tutorial).
3. LateUpdate: cursor livre também quando ComoJogar.Aberto.
4. PodePausar: false se ComoJogar.Aberto.

== StoryDirector.cs ==
Em Opening(), logo depois de `yield return ui.PlayCard(openingLines, null, true);`:
  if (!endingStarted) { bool fechou = false; ComoJogar.Abrir(() => fechou = true); while (!fechou) yield return null; }
e só então segue o AudioDoJogo.PararMusica e o PlaySubtitles como hoje.

Rules: C# no estilo do MenuDoJogo (nomes e comentários em português, comentário só para o porquê). Unity 6, TMP, Input System (Keyboard.current/Gamepad.current). Sem pacote novo, sem asset novo.

Done when: só esses 3 arquivos aparecem em `git status --short Assets/Scripts` além das alterações que já existiam. No final, liste as APIs externas ao arquivo que você usou (para eu conferir que existem).
