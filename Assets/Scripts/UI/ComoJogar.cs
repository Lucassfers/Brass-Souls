using System.Collections;
using System.Text.RegularExpressions;
using BrassSouls.UI;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public class ComoJogar : MonoBehaviour
{
    struct Card
    {
        public string id, titulo, teclas, descricao;
        public Card(string id, string titulo, string teclas, string descricao)
        {
            this.id = id; this.titulo = titulo; this.teclas = teclas; this.descricao = descricao;
        }
    }

    struct Pagina
    {
        public string titulo;
        public Card[] cards;
        public Pagina(string titulo, params Card[] cards) { this.titulo = titulo; this.cards = cards; }
    }

    static readonly Pagina[] paginas =
    {
        new Pagina("MOVIMENTO",
            new Card("mov_andar", "Andar", "[W] [A] [S] [D]", "Mova-se pelo mundo. O personagem segue a direção da câmera."),
            new Card("mov_camera", "Câmera", "[Mouse]", "Mova o mouse para olhar ao redor e enxergar o perigo antes que ele te enxergue."),
            new Card("mov_correr", "Correr", "segurar [Shift]", "Corra enquanto segura Shift. Correr consome stamina — fique de olho na barra.")),
        new Pagina("COMBATE",
            new Card("com_leve", "Ataque leve", "[Clique esq.]", "Golpes rápidos. Clique de novo no tempo certo para encadear um combo."),
            new Card("com_pesado", "Ataque pesado", "[Shift] + [Clique esq.]", "Golpe lento e devastador. Segure para carregar e quebrar a postura do inimigo."),
            new Card("com_travar", "Travar alvo", "[Roda do mouse]", "Clique a roda para travar a câmera no inimigo. Mova o mouse para trocar de alvo.")),
        new Pagina("DEFESA",
            new Card("def_guarda", "Guarda", "segurar [Clique dir.]", "Erga o escudo para absorver golpes. Cada bloqueio gasta stamina; sem ela, sua guarda quebra."),
            new Card("def_aparar", "Aparar", "tocar [Clique dir.]", "Toque no instante exato do golpe para desviá-lo e deixar o inimigo vulnerável."),
            new Card("def_critico", "Golpe crítico", "[Clique esq.]", "Com o inimigo atordoado à sua frente, ataque para desferir um golpe crítico devastador.")),
        new Pagina("ESQUIVA",
            new Card("esq_rolar", "Rolamento", "[Espaço] + direção", "Role para atravessar ataques sem ser atingido. Também quebra barris e caixas."),
            new Card("esq_backstep", "Passo atrás", "[Espaço] parado", "Sem se mover, dê um salto rápido para trás e saia do alcance."),
            new Card("esq_contra", "Ataque na esquiva", "[Espaço] + [Clique esq.]", "Ataque logo após rolar ou recuar para punir o inimigo na hora.")),
        new Pagina("MUNDO",
            new Card("mun_interagir", "Interagir", "[E]", "Aproxime-se de portões, objetos e anotações e aperte E para interagir."),
            new Card("mun_caldeira", "Caldeira da Ordem", "[E]", "Acenda as caldeiras para restaurar a Ordem. Descanse nelas para recuperar a vida — é ali que você renasce."),
            new Card("mun_nevoa", "Névoa", "[E]", "Uma parede de névoa guarda a arena do chefe. Atravesse-a só quando estiver pronto.")),
    };

    sealed class CardVisual
    {
        public RectTransform rect;
        public CanvasGroup grupo;
        public BrassGraphic moldura;
        public float elevacao;
    }

    static ComoJogar instancia;
    public static bool Aberto => instancia && instancia.aberto;

    EstiloDosMenus estilo;
    Color corTexto, corRealce, corMetal, corApagada, corSuperficie, corElevada;
    CanvasGroup raiz;
    RectTransform conteudo, regua, anterior, proximo, promptAnterior, promptProximo;
    TextMeshProUGUI contador;
    readonly TextMeshProUGUI[] abas = new TextMeshProUGUI[paginas.Length];
    readonly BrassGraphic[] indicadores = new BrassGraphic[paginas.Length];
    readonly CardVisual[] cards = new CardVisual[3];
    System.Action aoFechar;
    bool aberto, fechando, trocando, veioDaPausa;
    int pagina;
    float tempoAberto, escalaAnterior, tempoRegua;
    Vector2 inicioRegua, alvoRegua;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Iniciar()
    {
        if (Application.isBatchMode || instancia) return;
        var go = new GameObject("Como Jogar");
        DontDestroyOnLoad(go);
        go.AddComponent<ComoJogar>();
    }

    void Awake()
    {
        instancia = this;
        estilo = Resources.Load<EstiloDosMenus>(EstiloDosMenus.CaminhoResources);
        BrassUIPalette p = estilo ? estilo.paleta : null;
        corTexto = p ? p.text : new Color32(0xD6, 0xCF, 0xB8, 0xFF);
        corRealce = p ? p.highlight : new Color32(0xE2, 0xC4, 0x89, 0xFF);
        corMetal = p ? p.metal : new Color32(0xA9, 0x84, 0x4E, 0xFF);
        corApagada = p ? p.textMuted : new Color32(0x86, 0x85, 0x77, 0xFF);
        corSuperficie = p ? p.surface : new Color32(0x0D, 0x0D, 0x0D, 0xFF);
        corElevada = p ? p.raised : new Color32(0x16, 0x16, 0x16, 0xFF);
        Montar();
        SceneManager.activeSceneChanged += AoTrocarCena;
    }

    public static void Abrir(System.Action aoFechar = null)
    {
        if (!instancia) Iniciar();
        if (!instancia || Aberto) return;
        instancia.Mostrar(aoFechar);
    }

    void Mostrar(System.Action retorno)
    {
        if (!EventSystem.current)
            new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
        EventSystem.current.SetSelectedGameObject(null);
        aoFechar = retorno;
        escalaAnterior = Time.timeScale;
        veioDaPausa = MenuDoJogo.Aberto;
        Time.timeScale = 0;
        if (PlayerInputManager.instance) PlayerInputManager.instance.enabled = false;
        aberto = true; fechando = trocando = false;
        tempoAberto = 0;
        pagina = 0;
        raiz.gameObject.SetActive(true);
        raiz.alpha = 0;
        raiz.blocksRaycasts = true;
        raiz.interactable = false;
        MontarCards();
        AtualizarPagina();
        regua.anchoredPosition = alvoRegua;
        tempoRegua = .25f;
        AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.AbrirMenu);
        StartCoroutine(AnimarAbertura());
    }

    void Update()
    {
        if (!aberto) return;
        tempoAberto += Time.unscaledDeltaTime;
        if (PlayerInputManager.instance) PlayerInputManager.instance.enabled = false;
        AtualizarRealces();
        tempoRegua += Time.unscaledDeltaTime;
        regua.anchoredPosition = Vector2.Lerp(inicioRegua, alvoRegua, Mathf.Clamp01(tempoRegua / .25f));
        if (fechando || tempoAberto < .35f) return;
        Keyboard t = Keyboard.current;
        Gamepad c = Gamepad.current;
        if ((t != null && (t.escapeKey.wasPressedThisFrame || t.backspaceKey.wasPressedThisFrame)) ||
            (c != null && (c.buttonEast.wasPressedThisFrame || c.startButton.wasPressedThisFrame)))
        {
            Fechar(false);
            return;
        }
        if (trocando) return;
        if (t != null)
        {
            for (int i = 0; i < paginas.Length; i++)
                if (t[(Key)((int)Key.Digit1 + i)].wasPressedThisFrame) { TrocarPagina(i); return; }
        }
        if ((t != null && (t.dKey.wasPressedThisFrame || t.rightArrowKey.wasPressedThisFrame ||
                t.enterKey.wasPressedThisFrame || t.spaceKey.wasPressedThisFrame)) ||
            (c != null && (c.buttonSouth.wasPressedThisFrame || c.dpad.right.wasPressedThisFrame))) Proxima();
        else if ((t != null && (t.aKey.wasPressedThisFrame || t.leftArrowKey.wasPressedThisFrame)) ||
            (c != null && c.dpad.left.wasPressedThisFrame)) TrocarPagina(pagina - 1);
    }

    bool PodeInteragir() => aberto && !fechando && !trocando && tempoAberto >= .35f;

    void Proxima()
    {
        if (!PodeInteragir()) return;
        if (pagina == paginas.Length - 1) Fechar(true);
        else TrocarPagina(pagina + 1);
    }

    void TrocarPagina(int indice)
    {
        if (!PodeInteragir() || indice < 0 || indice >= paginas.Length || indice == pagina) return;
        AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Navegar);
        StartCoroutine(AnimarPagina(indice));
    }

    void Fechar(bool comecar)
    {
        if (!aberto || fechando || tempoAberto < .35f) return;
        StopAllCoroutines();
        fechando = true;
        raiz.interactable = false;
        AudioDoJogo.TocarUI(comecar ? AudioDoJogo.SomDeUI.Confirmar : AudioDoJogo.SomDeUI.Voltar);
        StartCoroutine(AnimarFechamento());
    }

    void ConcluirFechamento()
    {
        aberto = false;
        raiz.gameObject.SetActive(false);
        raiz.blocksRaycasts = false;
        Time.timeScale = escalaAnterior;
        if (!MenuDoJogo.Aberto && PlayerInputManager.instance && WorldSaveGameManager.instance &&
            WorldSaveGameManager.instance.IsWorldScene(SceneManager.GetActiveScene().buildIndex))
            PlayerInputManager.instance.enabled = true;
        System.Action retorno = aoFechar;
        aoFechar = null;
        retorno?.Invoke();
    }

    void AoTrocarCena(Scene anterior, Scene atual)
    {
        if (!aberto) return;
        StopAllCoroutines();
        // A pausa pode já ter restaurado o tempo no seu próprio evento de troca de cena.
        if (veioDaPausa && !MenuDoJogo.Aberto) escalaAnterior = Time.timeScale;
        ConcluirFechamento();
    }

    void OnDestroy()
    {
        SceneManager.activeSceneChanged -= AoTrocarCena;
        if (aberto) ConcluirFechamento();
        if (instancia == this) instancia = null;
    }

    IEnumerator AnimarAbertura()
    {
        for (float t = 0; t < .4f; t += Time.unscaledDeltaTime)
        {
            float progresso = EaseOutCubic(t / .4f);
            raiz.alpha = progresso;
            conteudo.anchoredPosition = Vector2.down * (20 * (1 - progresso));
            yield return null;
        }
        raiz.alpha = 1;
        conteudo.anchoredPosition = Vector2.zero;
        raiz.interactable = true;
    }

    IEnumerator AnimarFechamento()
    {
        float inicio = raiz.alpha;
        for (float t = 0; t < .3f; t += Time.unscaledDeltaTime)
        {
            raiz.alpha = Mathf.Lerp(inicio, 0, t / .3f);
            yield return null;
        }
        ConcluirFechamento();
    }

    IEnumerator AnimarPagina(int indice)
    {
        trocando = true;
        raiz.interactable = false;
        int direcao = indice > pagina ? 1 : -1;
        for (float t = 0; t < .18f; t += Time.unscaledDeltaTime)
        {
            float progresso = t / .18f;
            for (int i = 0; i < cards.Length; i++)
            {
                cards[i].grupo.alpha = 1 - progresso;
                cards[i].rect.anchoredPosition = PosicaoCard(i) + Vector2.left * (direcao * 60 * progresso);
            }
            yield return null;
        }
        pagina = indice;
        MontarCards();
        AtualizarPagina();
        for (int i = 0; i < cards.Length; i++)
        {
            cards[i].grupo.alpha = 0;
            cards[i].rect.anchoredPosition = PosicaoCard(i) + Vector2.right * (direcao * 60);
        }
        for (float t = 0; t < .4f + .07f * (cards.Length - 1); t += Time.unscaledDeltaTime)
        {
            for (int i = 0; i < cards.Length; i++)
            {
                float progresso = EaseOutCubic(Mathf.Clamp01((t - .07f * i) / .4f));
                cards[i].grupo.alpha = progresso;
                cards[i].rect.anchoredPosition = PosicaoCard(i) + Vector2.right * (direcao * 60 * (1 - progresso));
            }
            yield return null;
        }
        for (int i = 0; i < cards.Length; i++)
        {
            cards[i].grupo.alpha = 1;
            cards[i].rect.anchoredPosition = PosicaoCard(i);
        }
        trocando = false;
        raiz.interactable = true;
    }

    static float EaseOutCubic(float t) => 1 - Mathf.Pow(1 - t, 3);
    static Vector2 PosicaoCard(int i) => new Vector2((i - 1) * 540, -20);

    void AtualizarRealces()
    {
        Vector2 mouse = Mouse.current != null ? Mouse.current.position.ReadValue() : new Vector2(-10000, -10000);
        for (int i = 0; i < abas.Length; i++)
            abas[i].color = i == pagina || RectTransformUtility.RectangleContainsScreenPoint((RectTransform)abas[i].transform.parent, mouse)
                ? corRealce : corApagada;
        if (trocando || fechando) return;
        for (int i = 0; i < cards.Length; i++)
        {
            CardVisual card = cards[i];
            bool sobre = RectTransformUtility.RectangleContainsScreenPoint(card.rect, mouse);
            card.elevacao = Mathf.MoveTowards(card.elevacao, sobre ? 1 : 0, Time.unscaledDeltaTime / .15f);
            card.rect.anchoredPosition = PosicaoCard(i) + Vector2.up * (6 * card.elevacao);
            card.moldura.color = Color.Lerp(corMetal, corRealce, card.elevacao);
        }
    }

    void AtualizarPagina()
    {
        contador.text = (pagina + 1) + " / " + paginas.Length;
        for (int i = 0; i < indicadores.Length; i++) indicadores[i].color = i == pagina ? corRealce : corApagada;
        anterior.gameObject.SetActive(pagina > 0);
        proximo.gameObject.SetActive(pagina < paginas.Length - 1);
        promptAnterior.gameObject.SetActive(pagina > 0);
        for (int i = promptProximo.childCount - 1; i >= 0; i--)
        {
            GameObject filho = promptProximo.GetChild(i).gameObject;
            filho.SetActive(false);
            Destroy(filho);
        }
        Teclas(promptProximo, pagina == paginas.Length - 1 ? "[Enter] Começar" : "[D] Próximo", 22);
        inicioRegua = regua.anchoredPosition;
        alvoRegua = new Vector2((pagina - 2) * 240, 318);
        tempoRegua = 0;
    }

    void Montar()
    {
        Canvas canvas = gameObject.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 96;
        CanvasScaler scaler = gameObject.AddComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = .5f;
        gameObject.AddComponent<GraphicRaycaster>();
        RectTransform fundo = Retangulo(transform, "Fundo");
        Esticar(fundo);
        raiz = fundo.gameObject.AddComponent<CanvasGroup>();
        fundo.gameObject.AddComponent<Image>().color = new Color(0, 0, 0, .92f);
        BrassGraphic atmosfera = Metal(fundo, "Atmosfera", BrassGraphic.Shape.Atmosphere, new Color(.10f, .075f, .04f, .3f));
        Esticar(atmosfera.rectTransform);
        atmosfera.edge = Color.clear;
        conteudo = Retangulo(fundo, "Conteúdo", Vector2.zero, new Vector2(1920, 1080));
        TextMeshProUGUI titulo = Texto(conteudo, "COMO JOGAR", 22, corMetal, new Vector2(0, 450), new Vector2(700, 42));
        titulo.characterSpacing = 12;
        Metal(conteudo, "Ornamento", BrassGraphic.Shape.Ornament, corMetal, new Vector2(0, 411), new Vector2(480, 22));
        for (int i = 0; i < paginas.Length; i++)
        {
            int indice = i;
            RectTransform aba = Retangulo(conteudo, paginas[i].titulo, new Vector2((i - 2) * 240, 351), new Vector2(220, 58));
            Botao(aba, () => TrocarPagina(indice));
            abas[i] = Texto(aba, paginas[i].titulo, 23, corApagada, Vector2.zero, new Vector2(220, 58));
            abas[i].characterSpacing = 3;
            if (i < paginas.Length - 1)
                Metal(conteudo, "Separador", BrassGraphic.Shape.Diamond, corMetal, new Vector2((i - 2) * 240 + 120, 351), new Vector2(6, 6));
        }
        regua = Metal(conteudo, "Aba ativa", BrassGraphic.Shape.Rule, corMetal, new Vector2(-480, 318), new Vector2(204, 8)).rectTransform;
        anterior = Seta(-866, -1, () => TrocarPagina(pagina - 1));
        proximo = Seta(866, 1, Proxima);
        Metal(conteudo, "Régua inferior", BrassGraphic.Shape.Rule, corMetal, new Vector2(0, -392), new Vector2(1580, 8));
        contador = Texto(conteudo, "", 24, corTexto, new Vector2(-738, -451), new Vector2(110, 48));
        for (int i = 0; i < paginas.Length; i++)
        {
            int indice = i;
            RectTransform ponto = Retangulo(conteudo, "Página " + (i + 1), new Vector2(-645 + i * 30, -451), new Vector2(28, 44));
            Botao(ponto, () => TrocarPagina(indice));
            indicadores[i] = Metal(ponto, "Diamante", BrassGraphic.Shape.Diamond, corApagada, Vector2.zero, new Vector2(8, 8));
        }
        promptAnterior = Prompt("Anterior", new Vector2(145, -451), new Vector2(240, 54), "[A] Anterior", () => TrocarPagina(pagina - 1));
        promptProximo = Prompt("Próximo", new Vector2(440, -451), new Vector2(300, 54), "", Proxima);
        Prompt("Fechar", new Vector2(725, -451), new Vector2(240, 54), "[Esc] Fechar", () => Fechar(false));
        raiz.gameObject.SetActive(false);
    }

    void MontarCards()
    {
        for (int i = 0; i < cards.Length; i++)
        {
            if (cards[i] != null)
            {
                cards[i].rect.gameObject.SetActive(false);
                Destroy(cards[i].rect.gameObject);
            }
            Card dados = paginas[pagina].cards[i];
            RectTransform rect = Retangulo(conteudo, dados.titulo, PosicaoCard(i), new Vector2(500, 600));
            rect.gameObject.AddComponent<Image>().color = corSuperficie;
            CanvasGroup grupo = rect.gameObject.AddComponent<CanvasGroup>();
            Image imagem = Retangulo(rect, "Imagem", new Vector2(0, 144), new Vector2(500, 312)).gameObject.AddComponent<Image>();
            imagem.raycastTarget = false;
            imagem.sprite = Resources.Load<Sprite>("UI/ComoJogar/" + dados.id);
            imagem.color = imagem.sprite ? Color.white : corElevada;
            imagem.preserveAspect = true;
            if (!imagem.sprite)
                Texto(imagem.rectTransform, dados.titulo.ToUpperInvariant(), 24, corApagada, Vector2.zero, new Vector2(450, 90));
            // Fade é horizontal; girá-lo funde a base da imagem com a superfície do card.
            BrassGraphic fade = Metal(imagem.rectTransform, "Sombra", BrassGraphic.Shape.Fade, corSuperficie,
                new Vector2(0, -86), new Vector2(140, 500));
            fade.rectTransform.localRotation = Quaternion.Euler(0, 0, 90);
            // Selo escuro: o número sumia sobre o céu claro das capturas.
            RectTransform selo = Retangulo(rect, "Selo", new Vector2(-218, 270), new Vector2(52, 40));
            selo.gameObject.AddComponent<Image>().color = new Color(corSuperficie.r, corSuperficie.g, corSuperficie.b, .85f);
            Esticar(Metal(selo, "Borda", BrassGraphic.Shape.Panel, corMetal).rectTransform);
            Texto(selo, (i + 1).ToString("00"), 22, corRealce, Vector2.zero, new Vector2(52, 40));
            TextMeshProUGUI titulo = Texto(rect, dados.titulo.ToUpperInvariant(), 30, corRealce,
                new Vector2(0, -52), new Vector2(452, 58), TextAlignmentOptions.Left);
            titulo.characterSpacing = 4;
            titulo.enableAutoSizing = true;
            titulo.fontSizeMin = 23;
            titulo.fontSizeMax = 30;
            RectTransform teclas = Retangulo(rect, "Teclas", new Vector2(0, -116), new Vector2(452, 48));
            Teclas(teclas, dados.teclas, 20);
            TextMeshProUGUI descricao = Texto(rect, dados.descricao, 22, corTexto,
                new Vector2(0, -215), new Vector2(452, 140), TextAlignmentOptions.TopLeft);
            descricao.textWrappingMode = TextWrappingModes.Normal;
            BrassGraphic moldura = Metal(rect, "Moldura", BrassGraphic.Shape.Panel, corMetal);
            Esticar(moldura.rectTransform);
            cards[i] = new CardVisual { rect = rect, grupo = grupo, moldura = moldura };
        }
    }

    void Teclas(RectTransform pai, string conteudoDasTeclas, float tamanho)
    {
        HorizontalLayoutGroup layout = pai.GetComponent<HorizontalLayoutGroup>();
        if (!layout) layout = pai.gameObject.AddComponent<HorizontalLayoutGroup>();
        layout.childAlignment = TextAnchor.MiddleLeft;
        layout.spacing = 8;
        layout.childControlWidth = layout.childControlHeight = true;
        layout.childForceExpandWidth = layout.childForceExpandHeight = false;
        foreach (Match token in Regex.Matches(conteudoDasTeclas, @"\[([^\]]+)\]|[^\s\[\]]+"))
        {
            bool tecla = token.Groups[1].Success;
            string rotulo = tecla ? token.Groups[1].Value : token.Value;
            RectTransform item = Retangulo(pai, rotulo);
            TextMeshProUGUI texto = Texto(item, rotulo, tamanho, tecla ? corTexto : corApagada, Vector2.zero, Vector2.zero);
            float largura = texto.GetPreferredValues(rotulo).x + (tecla ? 24 : 0);
            if (tecla)
            {
                item.gameObject.AddComponent<Image>().color = corElevada;
                BrassGraphic borda = Metal(item, "Borda", BrassGraphic.Shape.Panel, corMetal);
                Esticar(borda.rectTransform);
                texto.transform.SetAsLastSibling();
            }
            Esticar(texto.rectTransform);
            LayoutElement medida = item.gameObject.AddComponent<LayoutElement>();
            medida.minWidth = medida.preferredWidth = largura;
            medida.minHeight = medida.preferredHeight = 44;
        }
    }

    RectTransform Prompt(string nome, Vector2 posicao, Vector2 tamanho, string texto, UnityEngine.Events.UnityAction acao)
    {
        RectTransform rect = Retangulo(conteudo, nome, posicao, tamanho);
        Botao(rect, acao);
        Teclas(rect, texto, 22);
        return rect;
    }

    // Chevron de duas barras: a Cinzel não tem glifos de seta (◀ ▶ viravam quadrados).
    RectTransform Seta(float x, int lado, UnityEngine.Events.UnityAction acao)
    {
        RectTransform rect = Retangulo(conteudo, lado < 0 ? "Seta anterior" : "Seta próxima", new Vector2(x, -20), new Vector2(90, 220));
        Botao(rect, acao);
        for (int i = 0; i < 2; i++)
        {
            int sinal = i == 0 ? 1 : -1;
            RectTransform barra = Retangulo(rect, "Barra", new Vector2(0, sinal * 14), new Vector2(3, 42));
            barra.localRotation = Quaternion.Euler(0, 0, sinal * lado * 45);
            Image imagem = barra.gameObject.AddComponent<Image>();
            imagem.color = corMetal;
            imagem.raycastTarget = false;
        }
        return rect;
    }

    Button Botao(RectTransform rect, UnityEngine.Events.UnityAction acao)
    {
        Image area = rect.gameObject.AddComponent<Image>();
        area.color = Color.clear;
        Button botao = rect.gameObject.AddComponent<ComoJogarBotao>();
        botao.transition = Selectable.Transition.None;
        botao.navigation = new Navigation { mode = Navigation.Mode.None };
        botao.onClick.AddListener(() => { if (PodeInteragir()) acao(); });
        return botao;
    }

    TextMeshProUGUI Texto(RectTransform pai, string texto, float tamanho, Color cor, Vector2 posicao, Vector2 dimensoes,
        TextAlignmentOptions alinhamento = TextAlignmentOptions.Center)
    {
        TextMeshProUGUI t = Retangulo(pai, "Texto", posicao, dimensoes).gameObject.AddComponent<TextMeshProUGUI>();
        if (estilo && estilo.fonte) t.font = estilo.fonte;
        t.text = texto;
        t.fontSize = tamanho;
        t.color = cor;
        t.alignment = alinhamento;
        t.textWrappingMode = TextWrappingModes.NoWrap;
        t.raycastTarget = false;
        return t;
    }

    static BrassGraphic Metal(RectTransform pai, string nome, BrassGraphic.Shape forma, Color cor,
        Vector2 posicao = default, Vector2 tamanho = default)
    {
        BrassGraphic grafico = Retangulo(pai, nome, posicao, tamanho).gameObject.AddComponent<BrassGraphic>();
        grafico.shape = forma;
        grafico.color = cor;
        grafico.raycastTarget = false;
        return grafico;
    }

    static RectTransform Retangulo(Transform pai, string nome, Vector2 posicao = default, Vector2 tamanho = default)
    {
        var go = new GameObject(nome, typeof(RectTransform));
        go.layer = 5;
        go.transform.SetParent(pai, false);
        RectTransform rect = (RectTransform)go.transform;
        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(.5f, .5f);
        rect.anchoredPosition = posicao;
        rect.sizeDelta = tamanho;
        return rect;
    }

    static void Esticar(RectTransform rect)
    {
        rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
    }
}

// A navegação é lida uma vez pelo tutorial, evitando que Submit também acione o último botão clicado.
sealed class ComoJogarBotao : Button
{
    public override void OnSubmit(BaseEventData eventData) { }
}
