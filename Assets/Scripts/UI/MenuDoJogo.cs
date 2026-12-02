using System.Collections;
using System.Collections.Generic;
using BrassSouls.UI;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

// Menu do Esc (pausa) e tela de Configurações, iguais no mundo e na tela inicial.
// Também decide o cursor: preso e invisível no mundo; livre no menu principal e com qualquer menu aberto.
// Persistente e montado por código, como a IntroCinematicPlayer; fonte e cores vêm de Resources/UI/EstiloDosMenus.
public class MenuDoJogo : MonoBehaviour
{
    public static MenuDoJogo Instancia { get; private set; }
    public static bool Aberto => Instancia && (Instancia.pausado || Instancia.configAberta);

    const int OrdemDeDesenho = 95; // acima do cartão da história (90) e dos créditos (89)

    EstiloDosMenus estilo;
    Color corNormal, corRealce, corTitulo, corApagada;
    CanvasGroup raiz, painelPausa, painelConfig;
    Image cortina, escurecer;
    Selectable primeiroDaPausa, botaoComoJogarDaPausa, botaoConfigDaPausa, primeiroDaConfig;
    readonly List<LinhaDeOpcao> linhas = new List<LinhaDeOpcao>();
    GameObject selecaoAntesDaConfig;
    bool pausado, configAberta, saindo;
    List<Vector2Int> resolucoes;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Iniciar()
    {
        if (Application.isBatchMode || Instancia) return;
        var go = new GameObject("Menu do Jogo");
        DontDestroyOnLoad(go);
        go.AddComponent<MenuDoJogo>();
    }

    void Awake()
    {
        Instancia = this;
        estilo = Resources.Load<EstiloDosMenus>(EstiloDosMenus.CaminhoResources);
        BrassUIPalette p = estilo ? estilo.paleta : null;
        corNormal = p ? p.textIdle : new Color32(0xA0, 0x9C, 0x8B, 0xFF);
        corRealce = p ? p.highlight : new Color32(0xE2, 0xC4, 0x89, 0xFF);
        corTitulo = p ? p.metal : new Color32(0xA9, 0x84, 0x4E, 0xFF);
        corApagada = p ? p.textMuted : new Color32(0x86, 0x85, 0x77, 0xFF);
        Montar();
        SceneManager.activeSceneChanged += (_, __) => { if (pausado || configAberta) FecharTudo(); };
    }

    // ---------------------------------------------------------------- API pública

    // Chamado pelo botão "Configurações" da tela inicial.
    public static void AbrirConfiguracoes()
    {
        if (Instancia) Instancia.MostrarConfiguracoes();
    }

    // ---------------------------------------------------------------- entrada e cursor

    void Update()
    {
        if (ComoJogar.Aberto || saindo) return;
        Keyboard teclado = Keyboard.current;
        Gamepad controle = Gamepad.current;
        bool esc = (teclado != null && teclado.escapeKey.wasPressedThisFrame) || (controle != null && controle.startButton.wasPressedThisFrame);
        bool voltar = controle != null && controle.buttonEast.wasPressedThisFrame;
        bool f4 = teclado != null && teclado.f4Key.wasPressedThisFrame;

        if (configAberta)
        {
            // resolução e modo de tela só mudam no frame seguinte; o TMP ignora texto igual
            foreach (LinhaDeOpcao linha in linhas) linha.Atualizar();
            if (esc || voltar || f4) { AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Voltar); FecharConfiguracoes(); }
        }
        else if (pausado)
        {
            if (esc || voltar) { AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Voltar); Continuar(); }
        }
        else if (esc && PodePausar())
        {
            AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.AbrirMenu);
            Pausar();
        }
        else if (f4 && !TelaDeCreditos.Tocando && !IntroCinematicPlayer.IsPlaying)
        {
            AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.AbrirMenu);
            MostrarConfiguracoes();
        }
    }

    void LateUpdate()
    {
        bool livre = !NoMundo() || Aberto || ComoJogar.Aberto || TelaDeCreditos.Tocando || saindo;
        CursorLockMode modo = livre ? CursorLockMode.None : CursorLockMode.Locked;
        if (Cursor.lockState != modo) Cursor.lockState = modo;
        if (Cursor.visible != livre) Cursor.visible = livre;
    }

    static bool NoMundo()
    {
        return WorldSaveGameManager.instance && WorldSaveGameManager.instance.IsWorldScene(SceneManager.GetActiveScene().buildIndex);
    }

    static bool PodePausar()
    {
        if (ComoJogar.Aberto || !NoMundo() || TelaDeCreditos.Tocando || IntroCinematicPlayer.IsPlaying) return false;
        return !(StoryUI.instance && StoryUI.instance.IsPlayingCard); // o Esc ali pula o cartão da história
    }

    // ---------------------------------------------------------------- pausa

    void Pausar()
    {
        pausado = true;
        Time.timeScale = 0;
        AudioListener.pause = true;
        if (PlayerInputManager.instance) PlayerInputManager.instance.enabled = false;
        Mostrar(painelPausa, primeiroDaPausa);
    }

    void Continuar()
    {
        pausado = false;
        Esconder(painelPausa);
        EsconderFundo();
        RetomarMundo();
    }

    void EsconderFundo()
    {
        raiz.alpha = 0;
        raiz.blocksRaycasts = false;
    }

    void RetomarMundo()
    {
        Time.timeScale = 1;
        AudioListener.pause = false;
        if (PlayerInputManager.instance && NoMundo()) PlayerInputManager.instance.enabled = true;
    }

    void FecharTudo()
    {
        configAberta = false;
        Esconder(painelConfig);
        if (pausado) Continuar();
    }

    IEnumerator VoltarAoMenuPrincipal()
    {
        saindo = true;
        yield return Fade(cortina, 1, .4f);
        pausado = false;
        Esconder(painelPausa);
        EsconderFundo();
        Time.timeScale = 1;
        AudioListener.pause = false;
        yield return FluxoDoJogo.VoltarAoMenu();
        yield return null;
        yield return Fade(cortina, 0, .6f);
        saindo = false;
    }

    // ---------------------------------------------------------------- configurações

    void MostrarConfiguracoes()
    {
        selecaoAntesDaConfig = EventSystem.current ? EventSystem.current.currentSelectedGameObject : null;
        resolucoes = ConfiguracoesDoJogo.Resolucoes();
        foreach (LinhaDeOpcao linha in linhas) linha.Atualizar();
        configAberta = true;
        Esconder(painelPausa);
        Mostrar(painelConfig, primeiroDaConfig);
    }

    void FecharConfiguracoes()
    {
        configAberta = false;
        Esconder(painelConfig);
        if (pausado)
        {
            Mostrar(painelPausa, botaoConfigDaPausa);
        }
        else
        {
            EsconderFundo();
            if (selecaoAntesDaConfig && EventSystem.current) EventSystem.current.SetSelectedGameObject(selecaoAntesDaConfig);
        }
    }

    // ---------------------------------------------------------------- montagem

    void Montar()
    {
        Canvas canvas = gameObject.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = OrdemDeDesenho;
        CanvasScaler scaler = gameObject.AddComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = .5f;
        gameObject.AddComponent<GraphicRaycaster>();

        RectTransform tela = Retangulo(transform, "Fundo");
        Esticar(tela);
        raiz = tela.gameObject.AddComponent<CanvasGroup>();
        raiz.alpha = 0; raiz.blocksRaycasts = false;
        escurecer = tela.gameObject.AddComponent<Image>(); // também bloqueia cliques no que está atrás

        painelPausa = MontarPausa(tela);
        painelConfig = MontarConfiguracoes(tela);

        cortina = Retangulo(transform, "Cortina").gameObject.AddComponent<Image>();
        Esticar(cortina.rectTransform);
        cortina.color = new Color(0, 0, 0, 0);
        cortina.raycastTarget = false;
    }

    CanvasGroup MontarPausa(RectTransform pai)
    {
        RectTransform coluna = Coluna(pai, "Pausa", 700);
        Titulo(coluna, "Pausado");
        var botoes = new List<Selectable>
        {
            Botao(coluna, "Continuar", Continuar),
            Botao(coluna, "Como jogar", () =>
            {
                Esconder(painelPausa);
                AudioListener.pause = false;
                ComoJogar.Abrir(() =>
                {
                    if (!pausado) return;
                    AudioListener.pause = true;
                    Mostrar(painelPausa, botaoComoJogarDaPausa);
                });
            }),
            Botao(coluna, "Configurações", MostrarConfiguracoes),
            Botao(coluna, "Voltar ao menu principal", () => StartCoroutine(VoltarAoMenuPrincipal())),
            Botao(coluna, "Sair do jogo", FluxoDoJogo.SairDoJogo),
        };
        Encadear(botoes);
        primeiroDaPausa = botoes[0];
        botaoComoJogarDaPausa = botoes[1];
        botaoConfigDaPausa = botoes[2];
        return Grupo(coluna);
    }

    CanvasGroup MontarConfiguracoes(RectTransform pai)
    {
        RectTransform coluna = Coluna(pai, "Configurações", 1000);
        Titulo(coluna, "Configurações");

        var itens = new List<Selectable>
        {
            Linha(coluna, "Qualidade",
                () => GraphicsQualityManager.Instance ? GraphicsQualityManager.Instance.CurrentPreset : "-",
                d => Ciclar(GraphicsQualityManager.Presets, GraphicsQualityManager.Instance.CurrentPreset, d, GraphicsQualityManager.Instance.SetPreset)),
            Linha(coluna, "Limite de FPS",
                () => GraphicsQualityManager.Instance ? GraphicsQualityManager.FpsLabels[GraphicsQualityManager.Instance.CurrentFpsLimit] : "-",
                d => GraphicsQualityManager.Instance.SetFpsLimit(Repetir(GraphicsQualityManager.Instance.CurrentFpsLimit + d, GraphicsQualityManager.FpsLabels.Length))),
            Linha(coluna, "Modo de tela",
                () => ConfiguracoesDoJogo.NomesDosModos[ConfiguracoesDoJogo.IndiceDoModo()],
                d => ConfiguracoesDoJogo.DefinirModo(Repetir(ConfiguracoesDoJogo.IndiceDoModo() + d, ConfiguracoesDoJogo.NomesDosModos.Length))),
            Linha(coluna, "Resolução",
                () => Screen.width + " × " + Screen.height,
                d => MudarResolucao(d)),
            Linha(coluna, "Sensibilidade da câmera",
                () => Mathf.RoundToInt(ConfiguracoesDoJogo.Sensibilidade * 100) + "%",
                d => ConfiguracoesDoJogo.Sensibilidade = ConfiguracoesDoJogo.Sensibilidades[Mathf.Clamp(ConfiguracoesDoJogo.IndiceDaSensibilidade() + d, 0, ConfiguracoesDoJogo.Sensibilidades.Length - 1)]),
            Linha(coluna, "Volume da música",
                () => Mathf.RoundToInt(AudioDoJogo.VolumeMusica * 100) + "%",
                d => AudioDoJogo.VolumeMusica = PassoDeVolume(AudioDoJogo.VolumeMusica, d)),
            Linha(coluna, "Volume dos efeitos",
                () => Mathf.RoundToInt(AudioDoJogo.VolumeEfeitos * 100) + "%",
                d => AudioDoJogo.VolumeEfeitos = PassoDeVolume(AudioDoJogo.VolumeEfeitos, d)),
        };
        Espaco(coluna, 20);
        itens.Add(Botao(coluna, "Voltar", FecharConfiguracoes));
        Encadear(itens);
        primeiroDaConfig = itens[0];

        TextMeshProUGUI dica = Texto(coluna, "Esc  ·  Voltar", 22, corApagada, TextAlignmentOptions.Center);
        dica.gameObject.AddComponent<LayoutElement>().preferredHeight = 60;
        return Grupo(coluna);
    }

    void MudarResolucao(int direcao)
    {
        if (resolucoes == null || resolucoes.Count == 0) return;
        int atual = resolucoes.IndexOf(new Vector2Int(Screen.width, Screen.height));
        if (atual < 0) atual = resolucoes.Count - 1;
        ConfiguracoesDoJogo.DefinirResolucao(resolucoes[Repetir(atual + direcao, resolucoes.Count)]);
    }

    static void Ciclar(string[] opcoes, string atual, int direcao, System.Action<string> aplicar)
    {
        aplicar(opcoes[Repetir(System.Array.IndexOf(opcoes, atual) + direcao, opcoes.Length)]);
    }

    static int Repetir(int i, int n) => ((i % n) + n) % n;

    static float PassoDeVolume(float atual, int direcao) => Mathf.Clamp01(Mathf.Round(atual * 10 + direcao) / 10f);

    // ---------------------------------------------------------------- peças

    void Mostrar(CanvasGroup painel, Selectable selecionar)
    {
        GarantirEventSystem();
        // no mundo o cenário aparece escurecido atrás; no menu principal o fundo é opaco (a logo atrapalharia a leitura)
        escurecer.color = new Color(.05f, .05f, .05f, NoMundo() ? .92f : 1f);
        raiz.alpha = 1; raiz.blocksRaycasts = true;
        painel.gameObject.SetActive(true);
        if (selecionar) EventSystem.current.SetSelectedGameObject(selecionar.gameObject);
    }

    static void Esconder(CanvasGroup painel) => painel.gameObject.SetActive(false);

    static void GarantirEventSystem()
    {
        if (EventSystem.current) return;
        // Na cena ativa, para não duplicar com o EventSystem do menu principal quando ele carregar.
        new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
    }

    RectTransform Coluna(RectTransform pai, string nome, float largura)
    {
        RectTransform coluna = Retangulo(pai, nome);
        coluna.anchorMin = coluna.anchorMax = coluna.pivot = new Vector2(.5f, .5f);
        coluna.sizeDelta = new Vector2(largura, 0);
        VerticalLayoutGroup layout = coluna.gameObject.AddComponent<VerticalLayoutGroup>();
        layout.childAlignment = TextAnchor.UpperCenter;
        layout.spacing = 6;
        layout.childControlWidth = layout.childControlHeight = true;
        layout.childForceExpandWidth = true;
        layout.childForceExpandHeight = false;
        coluna.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
        coluna.gameObject.SetActive(false);
        return coluna;
    }

    static CanvasGroup Grupo(RectTransform rect) => rect.gameObject.AddComponent<CanvasGroup>();

    void Titulo(RectTransform pai, string texto)
    {
        TextMeshProUGUI titulo = Texto(pai, texto.ToUpperInvariant(), 44, corTitulo, TextAlignmentOptions.Center);
        titulo.characterSpacing = 18;
        titulo.gameObject.AddComponent<LayoutElement>().preferredHeight = 90;
        Image regua = Retangulo(pai, "Régua").gameObject.AddComponent<Image>();
        regua.color = new Color(corTitulo.r, corTitulo.g, corTitulo.b, .45f);
        regua.raycastTarget = false;
        regua.gameObject.AddComponent<LayoutElement>().preferredHeight = 1;
        Espaco(pai, 30);
    }

    Selectable Botao(RectTransform pai, string texto, UnityEngine.Events.UnityAction acao)
    {
        RectTransform rect = Retangulo(pai, texto);
        rect.gameObject.AddComponent<LayoutElement>().preferredHeight = 66;
        Button botao = rect.gameObject.AddComponent<Button>();
        botao.transition = Selectable.Transition.None;
        botao.onClick.AddListener(acao);
        Image area = rect.gameObject.AddComponent<Image>();
        area.color = Color.clear; // área de clique

        TextMeshProUGUI rotulo = Texto(rect, texto, 34, corNormal, TextAlignmentOptions.Center);
        Esticar(rotulo.rectTransform);
        CanvasGroup selecao = Sublinhado(rect, 260);

        BrassButtonVisual visual = rect.gameObject.AddComponent<BrassButtonVisual>();
        visual.label = rotulo;
        visual.selection = selecao;
        visual.palette = estilo ? estilo.paleta : null;
        return botao;
    }

    Selectable Linha(RectTransform pai, string nome, System.Func<string> ler, System.Action<int> mudar)
    {
        RectTransform rect = Retangulo(pai, nome);
        rect.gameObject.AddComponent<LayoutElement>().preferredHeight = 64;
        Image area = rect.gameObject.AddComponent<Image>();
        area.color = Color.clear;

        LinhaDeOpcao linha = rect.gameObject.AddComponent<LinhaDeOpcao>();
        linha.transition = Selectable.Transition.None;
        linha.nome = Texto(rect, nome, 32, corNormal, TextAlignmentOptions.Left);
        Esticar(linha.nome.rectTransform);
        linha.nome.rectTransform.offsetMin = new Vector2(40, 0);
        linha.valor = Texto(rect, "", 32, corNormal, TextAlignmentOptions.Right);
        Esticar(linha.valor.rectTransform);
        linha.valor.rectTransform.offsetMax = new Vector2(-40, 0);
        // sublinhado fino (como nos botões) em vez de faixa translúcida
        RectTransform sublinhado = Retangulo(rect, "Realce");
        sublinhado.anchorMin = new Vector2(0, 0); sublinhado.anchorMax = new Vector2(1, 0);
        sublinhado.pivot = new Vector2(.5f, 0);
        sublinhado.offsetMin = new Vector2(40, 6); sublinhado.offsetMax = new Vector2(-40, 8);
        Image realce = sublinhado.gameObject.AddComponent<Image>();
        realce.color = Color.clear;
        realce.raycastTarget = false;
        linha.realce = realce;
        linha.corNormal = corNormal;
        linha.corRealce = corRealce;
        linha.ler = ler;
        linha.mudar = mudar;
        linha.Atualizar();
        linhas.Add(linha);
        return linha;
    }

    CanvasGroup Sublinhado(RectTransform pai, float largura)
    {
        RectTransform rect = Retangulo(pai, "Seleção");
        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(.5f, 0);
        rect.sizeDelta = new Vector2(largura, 2);
        rect.anchoredPosition = new Vector2(0, 8);
        Image linha = rect.gameObject.AddComponent<Image>();
        linha.color = corRealce;
        linha.raycastTarget = false;
        CanvasGroup grupo = rect.gameObject.AddComponent<CanvasGroup>();
        grupo.alpha = 0;
        return grupo;
    }

    TextMeshProUGUI Texto(RectTransform pai, string texto, float tamanho, Color cor, TextAlignmentOptions alinhamento)
    {
        TextMeshProUGUI t = Retangulo(pai, "Texto").gameObject.AddComponent<TextMeshProUGUI>();
        if (estilo && estilo.fonte) t.font = estilo.fonte;
        t.text = texto;
        t.fontSize = tamanho;
        t.color = cor;
        t.alignment = alinhamento;
        t.textWrappingMode = TextWrappingModes.NoWrap;
        t.raycastTarget = false;
        return t;
    }

    static void Encadear(List<Selectable> itens)
    {
        for (int i = 0; i < itens.Count; i++)
        {
            Navigation nav = new Navigation { mode = Navigation.Mode.Explicit, wrapAround = false };
            nav.selectOnUp = itens[(i - 1 + itens.Count) % itens.Count];
            nav.selectOnDown = itens[(i + 1) % itens.Count];
            itens[i].navigation = nav;
        }
    }

    static void Espaco(RectTransform pai, float altura)
    {
        Retangulo(pai, "Espaço").gameObject.AddComponent<LayoutElement>().preferredHeight = altura;
    }

    static RectTransform Retangulo(Transform pai, string nome)
    {
        var go = new GameObject(nome, typeof(RectTransform));
        go.layer = 5;
        go.transform.SetParent(pai, false);
        return (RectTransform)go.transform;
    }

    static void Esticar(RectTransform rect)
    {
        rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
    }

    static IEnumerator Fade(Graphic grafico, float alvo, float duracao)
    {
        Color c = grafico.color;
        float inicio = c.a;
        for (float t = 0; t < duracao; t += Time.unscaledDeltaTime)
        {
            c.a = Mathf.Lerp(inicio, alvo, t / duracao);
            grafico.color = c;
            yield return null;
        }
        c.a = alvo;
        grafico.color = c;
    }
}
