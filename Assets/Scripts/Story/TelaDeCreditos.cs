using System.Collections;
using BrassSouls.UI;
using TMPro;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

// Encerramento após o boss final: epílogo, créditos subindo sob a logo do relógio, cartão de agradecimento,
// os ponteiros param em 12:00, "FIM" e volta à tela inicial. Local em cada máquina, sem estado de rede.
// Montado por código (como a IntroCinematicPlayer); textos em Resources/Creditos/CreditosDoJogo.asset.
public class TelaDeCreditos : MonoBehaviour
{
    public static bool Tocando { get; private set; }

    // Paleta da UI (BrassUIPalette)
    static readonly Color Fundo = new Color32(0x0D, 0x0D, 0x0D, 0xFF);
    static readonly Color Latao = new Color32(0xE2, 0xC4, 0x89, 0xFF);
    static readonly Color Texto = new Color32(0xD6, 0xCF, 0xB8, 0xFF);
    static readonly Color Apagado = new Color32(0x86, 0x85, 0x77, 0xFF);

    const int OrdemDeDesenho = 89;          // acima do HUD (0–2), abaixo do cartão da StoryUI (90)
    const float SegurarParaPular = 1.2f;
    const float AlturaDaLogo = 300f;
    const float TopoDaRolagem = 420f;       // abaixo da logo

    CreditosDoJogo dados;
    CanvasGroup tudo, conteudoGeral, grupoEpilogo, grupoLogo, grupoRolagem, grupoCartao, grupoFim, grupoPular;
    RectTransform areaRolagem, listaRolagem, barraPular;
    BrassLogoClock relogio;

    float horas = 10f + 10f / 60f;  // começa em 10:10, a pose clássica de vitrine de relógio
    float segundos;
    bool relogioParado;
    bool pular;
    float segurando, ultimoToque = -99f;

    public static void Tocar()
    {
        if (Tocando) return;

        CreditosDoJogo dados = Resources.Load<CreditosDoJogo>(CreditosDoJogo.CaminhoResources);
        if (!dados)
        {
            Debug.LogWarning("Créditos não encontrados em Resources/" + CreditosDoJogo.CaminhoResources);
            return;
        }

        Tocando = true;
        GameObject raiz = new GameObject("Créditos Finais", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(CanvasGroup));
        DontDestroyOnLoad(raiz); // cobre a troca de cena e some com fade já no menu
        TelaDeCreditos tela = raiz.AddComponent<TelaDeCreditos>();
        tela.dados = dados;
        tela.Montar();
        tela.StartCoroutine(tela.Sequencia());
    }

    // ---------------------------------------------------------------- montagem

    void Montar()
    {
        Canvas canvas = GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = OrdemDeDesenho;
        CanvasScaler scaler = GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = .5f;
        tudo = GetComponent<CanvasGroup>();
        tudo.alpha = 0;
        tudo.blocksRaycasts = true;

        RectTransform raiz = (RectTransform)transform;
        Image fundo = Novo<Image>(raiz, "Fundo");
        Esticar(fundo.rectTransform);
        fundo.color = Fundo;

        RectTransform geral = Retangulo(raiz, "Conteúdo");
        Esticar(geral);
        conteudoGeral = geral.gameObject.AddComponent<CanvasGroup>();

        MontarEpilogo(geral);
        MontarLogo(geral);
        MontarRolagem(geral);
        MontarCartaoFinal(geral);
        MontarAvisoDePular(raiz);
    }

    void MontarEpilogo(RectTransform pai)
    {
        RectTransform rect = Retangulo(pai, "Epílogo");
        Centro(rect, new Vector2(1300, 500), Vector2.zero);
        grupoEpilogo = Grupo(rect);
        TextMeshProUGUI texto = Rotulo(rect, dados.epilogo, 40, Texto);
        Esticar(texto.rectTransform);
        texto.lineSpacing = 18;
    }

    void MontarLogo(RectTransform pai)
    {
        RectTransform rect = Retangulo(pai, "Logo");
        rect.anchorMin = rect.anchorMax = new Vector2(.5f, 1);
        rect.pivot = new Vector2(.5f, 1);
        rect.anchoredPosition = new Vector2(0, -70);
        rect.sizeDelta = new Vector2(AlturaDaLogo, AlturaDaLogo);
        grupoLogo = Grupo(rect);
        if (!dados.prefabLogo) return;

        RectTransform logo = (RectTransform)Instantiate(dados.prefabLogo, rect, false).transform;
        logo.anchorMin = logo.anchorMax = logo.pivot = new Vector2(.5f, 1);
        logo.anchoredPosition = Vector2.zero;
        float escala = AlturaDaLogo / Mathf.Max(1, logo.rect.height);
        logo.localScale = new Vector3(escala, escala, 1);
        relogio = logo.GetComponentInChildren<BrassLogoClock>();
        if (relogio) relogio.externalControl = true;
    }

    void MontarRolagem(RectTransform pai)
    {
        areaRolagem = Retangulo(pai, "Área da Rolagem");
        areaRolagem.anchorMin = new Vector2(0, 0);
        areaRolagem.anchorMax = new Vector2(1, 1);
        areaRolagem.offsetMin = new Vector2(0, 40);
        areaRolagem.offsetMax = new Vector2(0, -TopoDaRolagem);
        RectMask2D mascara = areaRolagem.gameObject.AddComponent<RectMask2D>();
        mascara.softness = new Vector2Int(0, 90); // nomes surgem e somem no vapor, sem corte seco
        grupoRolagem = Grupo(areaRolagem);

        listaRolagem = Retangulo(areaRolagem, "Lista");
        listaRolagem.anchorMin = listaRolagem.anchorMax = listaRolagem.pivot = new Vector2(.5f, 1);
        listaRolagem.sizeDelta = new Vector2(1400, 0);
        Coluna(listaRolagem, 14);

        if (dados.secoes == null) return;
        foreach (CreditosDoJogo.Secao secao in dados.secoes)
        {
            if (!string.IsNullOrEmpty(secao.titulo))
            {
                TextMeshProUGUI titulo = Rotulo(listaRolagem, secao.titulo.ToUpperInvariant(), 28, Latao);
                titulo.characterSpacing = 14;
            }
            if (secao.linhas != null)
                foreach (string linha in secao.linhas)
                    Rotulo(listaRolagem, linha, 36, Texto);
            Espaco(listaRolagem, 90);
        }
    }

    void MontarCartaoFinal(RectTransform pai)
    {
        RectTransform cartao = Retangulo(pai, "Cartão Final");
        cartao.anchorMin = cartao.anchorMax = cartao.pivot = new Vector2(.5f, 1);
        cartao.anchoredPosition = new Vector2(0, -TopoDaRolagem - 30);
        cartao.sizeDelta = new Vector2(1400, 0);
        Coluna(cartao, 22);
        grupoCartao = Grupo(cartao);

        TextMeshProUGUI agradecimento = Rotulo(cartao, dados.agradecimento, 36, Texto);
        agradecimento.lineSpacing = 14;
        Espaco(cartao, 26);

        if (dados.logoDaInstituicao)
        {
            Image logo = Novo<Image>(cartao, "Logo da Instituição");
            logo.sprite = dados.logoDaInstituicao;
            logo.preserveAspect = true;
            logo.color = Texto; // logo branca no mesmo branco-osso do texto
            LayoutElement tamanho = logo.gameObject.AddComponent<LayoutElement>();
            tamanho.preferredHeight = 110;
        }
        else
        {
            Rotulo(cartao, "[ LOGO DA INSTITUIÇÃO ]", 24, Apagado);
        }

        Rotulo(cartao, dados.rodapeAcademico, 24, Apagado);

        RectTransform fim = Retangulo(pai, "Fim");
        fim.anchorMin = fim.anchorMax = fim.pivot = new Vector2(.5f, 0);
        fim.anchoredPosition = new Vector2(0, 70);
        fim.sizeDelta = new Vector2(800, 100);
        grupoFim = Grupo(fim);
        TextMeshProUGUI textoFim = Rotulo(fim, dados.textoFim, 60, Latao);
        Esticar(textoFim.rectTransform);
        textoFim.characterSpacing = 40;
    }

    void MontarAvisoDePular(RectTransform pai)
    {
        RectTransform aviso = Retangulo(pai, "Pular");
        aviso.anchorMin = aviso.anchorMax = aviso.pivot = new Vector2(1, 0);
        aviso.anchoredPosition = new Vector2(-60, 50);
        aviso.sizeDelta = new Vector2(360, 40);
        grupoPular = Grupo(aviso);
        TextMeshProUGUI texto = Rotulo(aviso, "Segure para pular", 22, Apagado);
        Esticar(texto.rectTransform);
        texto.alignment = TextAlignmentOptions.Right;

        Image barra = Novo<Image>(aviso, "Progresso");
        barraPular = barra.rectTransform;
        barraPular.anchorMin = barraPular.anchorMax = barraPular.pivot = new Vector2(1, 0);
        barraPular.sizeDelta = new Vector2(220, 2);
        barraPular.anchoredPosition = new Vector2(0, -6);
        barraPular.localScale = new Vector3(0, 1, 1);
        barra.color = Latao;
    }

    // ---------------------------------------------------------------- sequência

    IEnumerator Sequencia()
    {
        if (PlayerInputManager.instance) PlayerInputManager.instance.enabled = false;

        // O cartão da história (ordem 90) cobre a tela; entramos já pretos por baixo dele para o mundo não reaparecer.
        StoryUI historia = StoryUI.instance;
        if (historia && historia.IsPlayingCard)
        {
            yield return Esperar(1.3f, false); // fade de entrada do cartão
            tudo.alpha = 1;
            while (historia && historia.IsPlayingCard) yield return null;
        }
        else
        {
            yield return Fade(tudo, 1, 2.5f);
        }
        float volumeOriginal = AudioListener.volume;
        StartCoroutine(Volume(volumeOriginal * .35f, 3f)); // sem música: só a ambiência do mundo, baixinha

        if (!string.IsNullOrWhiteSpace(dados.epilogo))
        {
            yield return Fade(grupoEpilogo, 1, 1.8f);
            yield return Esperar(dados.duracaoEpilogo, true);
            yield return Fade(grupoEpilogo, 0, 1.5f);
            pular = false;
        }

        // Créditos subindo sob a logo; os ponteiros correm.
        StartCoroutine(Fade(grupoLogo, 1, 2.5f));
        grupoRolagem.alpha = 1;
        LayoutRebuilder.ForceRebuildLayoutImmediate(listaRolagem);
        float y = -areaRolagem.rect.height;
        float fimDaLista = listaRolagem.rect.height;
        while (y < fimDaLista && !pular)
        {
            y += dados.velocidadeRolagem * Time.unscaledDeltaTime;
            listaRolagem.anchoredPosition = new Vector2(0, y);
            yield return null;
        }
        // Pular a rolagem leva ao agradecimento, que sempre aparece.
        pular = false;
        segurando = 0;
        yield return Fade(grupoRolagem, 0, .8f);

        yield return Fade(grupoCartao, 1, 2.2f);
        yield return PararRelogio(3.5f);
        yield return Fade(grupoFim, 1, 1.6f);
        yield return Esperar(dados.duracaoCartaoFinal, true);

        yield return Fade(conteudoGeral, 0, 2.2f);
        yield return VoltarAoMenu(volumeOriginal);
    }

    IEnumerator PararRelogio(float duracao)
    {
        relogioParado = true;
        float h0 = horas, s0 = segundos;
        // Para em 10:10:40: no XII os ponteiros somem atrás da lâmina; 10:10 fica visível dos dois lados dela.
        const float dezEDez = 10f + 10f / 60f;
        float alvoH = Mathf.Ceil((horas + 3f - dezEDez) / 12f) * 12f + dezEDez;   // depois de pelo menos 3 h de volta
        float alvoS = Mathf.Ceil((segundos + 60f - 40f) / 60f) * 60f + 40f;       // ponteiro dos segundos no VIII
        float giro0 = relogio ? relogio.gearSpeed : 0;
        for (float t = 0; t < duracao; t += Time.unscaledDeltaTime)
        {
            float k = 1 - Mathf.Pow(1 - t / duracao, 3); // desacelera como um mecanismo perdendo corda
            horas = Mathf.Lerp(h0, alvoH, k);
            segundos = Mathf.Lerp(s0, alvoS, k);
            if (relogio) { relogio.gearSpeed = Mathf.Lerp(giro0, 0, k); relogio.ShowTime(horas, segundos); }
            yield return null;
        }
        horas = alvoH; segundos = alvoS;
        if (relogio) { relogio.gearSpeed = 0; relogio.ShowTime(horas, segundos); }
    }

    IEnumerator VoltarAoMenu(float volumeOriginal)
    {
        // O boss já salvou ao morrer; salvar de novo guarda o que mudou depois (caldeira, posição).
        if (WorldSaveGameManager.instance && WorldSaveGameManager.instance.player)
            WorldSaveGameManager.instance.SaveGame();

        // Encerra a sessão (host ou cliente) para a tela inicial poder abrir o host de novo na mesma porta.
        NetworkManager rede = NetworkManager.Singleton;
        if (rede && rede.IsListening)
        {
            rede.Shutdown();
            while (rede.ShutdownInProgress) yield return null;
        }

        AsyncOperation carregar = SceneManager.LoadSceneAsync(0);
        while (!carregar.isDone) yield return null;
        yield return null;

        AudioListener.volume = volumeOriginal;
        yield return Fade(tudo, 0, 1.5f);
        Tocando = false;
        Destroy(gameObject);
    }

    // ---------------------------------------------------------------- relógio e pular

    void Update()
    {
        if (relogio && !relogioParado)
        {
            horas += .4f * Time.unscaledDeltaTime;      // ponteiro dos minutos dá uma volta a cada 2,5 s
            segundos += 20f * Time.unscaledDeltaTime;
            relogio.ShowTime(horas, segundos);
        }

        if (BotaoDePularSegurado())
        {
            ultimoToque = Time.unscaledTime;
            segurando += Time.unscaledDeltaTime;
            if (segurando >= SegurarParaPular) { pular = true; segurando = 0; }
        }
        else
        {
            segurando = Mathf.Max(0, segurando - 2 * Time.unscaledDeltaTime);
        }

        barraPular.localScale = new Vector3(segurando / SegurarParaPular, 1, 1);
        float alvo = Time.unscaledTime - ultimoToque < 3f ? 1 : 0;
        grupoPular.alpha = Mathf.MoveTowards(grupoPular.alpha, alvo, 3 * Time.unscaledDeltaTime);
    }

    static bool BotaoDePularSegurado()
    {
        Keyboard teclado = Keyboard.current;
        if (teclado != null && (teclado.eKey.isPressed || teclado.enterKey.isPressed || teclado.spaceKey.isPressed || teclado.escapeKey.isPressed))
            return true;
        Gamepad controle = Gamepad.current;
        return controle != null && (controle.buttonSouth.isPressed || controle.startButton.isPressed);
    }

    // ---------------------------------------------------------------- utilitários

    IEnumerator Esperar(float segundos, bool podePular)
    {
        for (float t = 0; t < segundos; t += Time.unscaledDeltaTime)
        {
            if (podePular && pular) { pular = false; yield break; }
            yield return null;
        }
    }

    IEnumerator Fade(CanvasGroup grupo, float alvo, float duracao)
    {
        float inicio = grupo.alpha;
        for (float t = 0; t < duracao; t += Time.unscaledDeltaTime)
        {
            grupo.alpha = Mathf.Lerp(inicio, alvo, Mathf.SmoothStep(0, 1, t / duracao));
            yield return null;
        }
        grupo.alpha = alvo;
    }

    IEnumerator Volume(float alvo, float duracao)
    {
        float inicio = AudioListener.volume;
        for (float t = 0; t < duracao && Tocando; t += Time.unscaledDeltaTime)
        {
            AudioListener.volume = Mathf.Lerp(inicio, alvo, t / duracao);
            yield return null;
        }
    }

    TextMeshProUGUI Rotulo(RectTransform pai, string texto, float tamanho, Color cor)
    {
        TextMeshProUGUI rotulo = Novo<TextMeshProUGUI>(pai, "Texto");
        if (dados.fonte) rotulo.font = dados.fonte;
        rotulo.text = texto ?? "";
        rotulo.fontSize = tamanho;
        rotulo.color = cor;
        rotulo.alignment = TextAlignmentOptions.Center;
        rotulo.textWrappingMode = TextWrappingModes.Normal;
        rotulo.raycastTarget = false;
        return rotulo;
    }

    static void Coluna(RectTransform rect, float espaco)
    {
        VerticalLayoutGroup coluna = rect.gameObject.AddComponent<VerticalLayoutGroup>();
        coluna.childAlignment = TextAnchor.UpperCenter;
        coluna.spacing = espaco;
        coluna.childControlWidth = coluna.childControlHeight = true;
        coluna.childForceExpandWidth = true;
        coluna.childForceExpandHeight = false;
        rect.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
    }

    static void Espaco(RectTransform pai, float altura)
    {
        RectTransform espaco = Retangulo(pai, "Espaço");
        espaco.gameObject.AddComponent<LayoutElement>().minHeight = altura;
    }

    static CanvasGroup Grupo(RectTransform rect)
    {
        CanvasGroup grupo = rect.gameObject.AddComponent<CanvasGroup>();
        grupo.alpha = 0;
        grupo.blocksRaycasts = grupo.interactable = false;
        return grupo;
    }

    static void Centro(RectTransform rect, Vector2 tamanho, Vector2 posicao)
    {
        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(.5f, .5f);
        rect.sizeDelta = tamanho;
        rect.anchoredPosition = posicao;
    }

    static void Esticar(RectTransform rect)
    {
        rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
    }

    static RectTransform Retangulo(Transform pai, string nome)
    {
        GameObject go = new GameObject(nome, typeof(RectTransform));
        go.layer = 5;
        go.transform.SetParent(pai, false);
        return (RectTransform)go.transform;
    }

    static T Novo<T>(Transform pai, string nome) where T : Component
    {
        return Retangulo(pai, nome).gameObject.AddComponent<T>();
    }

    void OnDestroy()
    {
        Tocando = false;
    }
}
